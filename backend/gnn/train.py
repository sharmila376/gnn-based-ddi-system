import os
import json
import numpy as np
import torch
import torch.nn.functional as F
from torch_geometric.data import Batch
from model import DDIModel, NUM_SEVERITIES
from molecular_encoder import smiles_to_mol_graph
from sklearn.metrics import roc_auc_score, f1_score, accuracy_score

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
GRAPH_PATH = os.path.join(PROCESSED_DIR, "ddi_graph.pt")
SMILES_CACHE_PATH = os.path.join(PROCESSED_DIR, "smiles_cache.json")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
MODEL_PATH = os.path.join(MODELS_DIR, "ddi_model.pth")
METRICS_PATH = os.path.join(MODELS_DIR, "metrics.json")

NUM_CLASSES = NUM_SEVERITIES + 1


def load_graph():
    graph = torch.load(GRAPH_PATH, weights_only=False)
    with open(SMILES_CACHE_PATH, "r") as f:
        smiles_cache = json.load(f)
    return graph, smiles_cache


def build_mol_batch(smiles_list):
    graphs = []
    node_ids = []
    for idx, smiles in enumerate(smiles_list):
        g = smiles_to_mol_graph(smiles)
        if g is not None:
            graphs.append(g)
            node_ids.append(idx)
    if not graphs:
        return None, []
    batch = Batch.from_data_list(graphs)
    return batch, node_ids


def split_edges(edge_index, edge_type, train_ratio=0.8, val_ratio=0.1, seed=42):
    torch.manual_seed(seed)
    num_edges = edge_index.size(1)
    perm = torch.randperm(num_edges)
    n_train = int(num_edges * train_ratio)
    n_val = int(num_edges * val_ratio)
    train_idx = perm[:n_train]
    val_idx = perm[n_train:n_train + n_val]
    test_idx = perm[n_train + n_val:]
    return {
        "train": (edge_index[:, train_idx], edge_type[train_idx]),
        "val": (edge_index[:, val_idx], edge_type[val_idx]),
        "test": (edge_index[:, test_idx], edge_type[test_idx]),
    }


def negative_sampling(edge_index, num_nodes, num_neg):
    src, dst = edge_index
    neg_src = torch.randint(0, num_nodes, (num_neg,))
    neg_dst = torch.randint(0, num_nodes, (num_neg,))
    mask = neg_src != neg_dst
    neg_src, neg_dst = neg_src[mask], neg_dst[mask]
    if len(neg_src) == 0:
        neg_src = torch.tensor([0])
        neg_dst = torch.tensor([1])
    return neg_src, neg_dst


def evaluate(model, node_emb, pos_edge_index, pos_edge_type, num_nodes, num_neg=None):
    model.eval()
    with torch.no_grad():
        pos_src = pos_edge_index[0]
        pos_dst = pos_edge_index[1]
        pos_logits = model.predict_link(node_emb, pos_src, pos_dst)
        pos_labels = pos_edge_type + 1
        n_pos = pos_labels.size(0)

        if num_neg is None:
            num_neg = n_pos
        neg_src, neg_dst = negative_sampling(pos_edge_index, num_nodes, num_neg)
        neg_logits = model.predict_link(node_emb, neg_src, neg_dst)
        neg_labels = torch.zeros(neg_logits.size(0), dtype=torch.long)

        logits = torch.cat([pos_logits, neg_logits], dim=0)
        labels = torch.cat([pos_labels, neg_labels], dim=0)
        probs = torch.softmax(logits, dim=-1).cpu().numpy()
        preds = probs.argmax(axis=1)
        labels_np = labels.cpu().numpy()

        acc = accuracy_score(labels_np, preds)
        try:
            binary_labels = (labels_np > 0).astype(int)
            binary_probs = 1.0 - probs[:, 0]
            auc = roc_auc_score(binary_labels, binary_probs)
        except ValueError:
            auc = 0.5
        f1_macro = f1_score(labels_np, preds, average="macro", zero_division=0)
        f1_binary = f1_score(binary_labels, (preds > 0).astype(int), zero_division=0)
    model.train()
    return {
        "accuracy": float(acc),
        "auc": float(auc),
        "f1_macro": float(f1_macro),
        "f1_binary": float(f1_binary),
    }


def train(epochs=60, lr=0.001, batch_edges=4000, seed=42):
    graph, smiles_cache = load_graph()
    num_nodes = graph.num_nodes
    edge_index = graph.edge_index
    edge_type = graph.edge_type
    smiles_list = graph.smiles

    mol_batch, mol_node_ids = build_mol_batch(smiles_list)
    print(f"Graph: {num_nodes} nodes, {edge_index.size(1)} severity-labeled edges")
    print(f"Molecular graphs built for {len(mol_node_ids)}/{num_nodes} drugs")

    splits = split_edges(edge_index, edge_type, seed=seed)
    train_edges, train_types = splits["train"]
    val_edges, val_types = splits["val"]
    test_edges, test_types = splits["test"]
    print(f"Edge split -> train: {train_edges.size(1)}, val: {val_edges.size(1)}, test: {test_edges.size(1)}")

    model = DDIModel(num_nodes=num_nodes, num_relations=NUM_SEVERITIES, hidden_dim=128)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-5)

    num_train_edges = train_edges.size(1)
    best_val_auc = 0.0
    best_state = None

    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        node_emb = model(
            train_edges, train_types,
            mol_data=mol_batch,
            mol_node_ids=torch.tensor(mol_node_ids, dtype=torch.long),
        )

        perm = torch.randperm(num_train_edges)[:batch_edges]
        pos_src = train_edges[0][perm]
        pos_dst = train_edges[1][perm]
        pos_logits = model.predict_link(node_emb, pos_src, pos_dst)
        pos_labels = train_types[perm] + 1

        neg_src, neg_dst = negative_sampling(train_edges, num_nodes, batch_edges)
        neg_logits = model.predict_link(node_emb, neg_src, neg_dst)
        neg_labels = torch.zeros(neg_logits.size(0), dtype=torch.long)

        logits = torch.cat([pos_logits, neg_logits], dim=0)
        labels = torch.cat([pos_labels, neg_labels], dim=0)
        loss = F.cross_entropy(logits, labels)

        loss.backward()
        optimizer.step()

        if (epoch + 1) % 5 == 0 or epoch == 0:
            val_metrics = evaluate(model, node_emb, val_edges, val_types, num_nodes)
            print(
                f"Epoch {epoch+1}/{epochs} | Loss: {loss.item():.4f} | "
                f"Val Acc: {val_metrics['accuracy']:.3f} | Val AUC: {val_metrics['auc']:.3f} | "
                f"Val F1-macro: {val_metrics['f1_macro']:.3f}"
            )
            if val_metrics["auc"] > best_val_auc:
                best_val_auc = val_metrics["auc"]
                best_state = {k: v.clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)
        print(f"Restored best model (val AUC: {best_val_auc:.4f})")

    final_node_emb = model(
        train_edges, train_types,
        mol_data=mol_batch,
        mol_node_ids=torch.tensor(mol_node_ids, dtype=torch.long),
    )
    test_metrics = evaluate(model, final_node_emb, test_edges, test_types, num_nodes)
    print("\n=== Test Set Evaluation ===")
    print(f"Accuracy:  {test_metrics['accuracy']:.4f}")
    print(f"AUC:       {test_metrics['auc']:.4f}")
    print(f"F1-macro:  {test_metrics['f1_macro']:.4f}")
    print(f"F1-binary: {test_metrics['f1_binary']:.4f}")

    os.makedirs(MODELS_DIR, exist_ok=True)
    torch.save({
        "model_state": model.state_dict(),
        "num_nodes": num_nodes,
        "num_relations": NUM_SEVERITIES,
        "hidden_dim": 128,
        "mol_node_ids": mol_node_ids,
        "train_edges": train_edges,
        "train_types": train_types,
    }, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

    with open(METRICS_PATH, "w") as f:
        json.dump({"test": test_metrics, "best_val_auc": best_val_auc}, f, indent=2)
    print(f"Metrics saved to {METRICS_PATH}")
    return test_metrics


if __name__ == "__main__":
    train()

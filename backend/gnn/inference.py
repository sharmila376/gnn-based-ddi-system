import os
import json
import torch
import torch.nn.functional as F
from torch_geometric.data import Batch
from model import DDIModel, NUM_SEVERITIES
from molecular_encoder import smiles_to_mol_graph

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
MODEL_PATH = os.path.join(MODELS_DIR, "ddi_model.pth")
DRUG_INDEX_PATH = os.path.join(PROCESSED_DIR, "drug_index.json")
SMILES_CACHE_PATH = os.path.join(PROCESSED_DIR, "smiles_cache.json")

SEVERITY_LABELS = {0: "Minor", 1: "Moderate", 2: "Major"}

NAME_ALIASES = {
    "aspirin": "acetylsalicylic acid",
    "tylenol": "acetaminophen",
    "paracetamol": "acetaminophen",
    "advil": "ibuprofen",
    "motrin": "ibuprofen",
    "coumadin": "warfarin",
    "jantoven": "warfarin",
    "plavix": "clopidogrel",
    "lipitor": "atorvastatin",
    "zocor": "simvastatin",
    "prilosec": "omeprazole",
    "zestril": "lisinopril",
    "glucophage": "metformin",
    "amoxil": "amoxicillin",
    "valtrex": "valacyclovir",
    "neurontin": "gabapentin",
    "lexapro": "escitalopram",
    "zoloft": "sertraline",
    "prozac": "fluoxetine",
    "xanax": "alprazolam",
}

COMMON_SMILES = {
    "aspirin": "CC(=O)Oc1ccccc1C(=O)O",
    "warfarin": "CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O",
    "tylenol": "CC(=O)Nc1ccc(O)cc1",
    "acetaminophen": "CC(=O)Nc1ccc(O)cc1",
    "ibuprofen": "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
    "coumadin": "CC(=O)CC(c1ccccc1)c1c(O)c2ccccc2oc1=O",
}


class DDIInference:
    def __init__(self, model_path=MODEL_PATH):
        with open(DRUG_INDEX_PATH, "r") as f:
            self.drug_idx = json.load(f)
        self.idx_to_drug = {v: k for k, v in self.drug_idx.items()}
        with open(SMILES_CACHE_PATH, "r") as f:
            self.smiles_cache = json.load(f)

        ckpt = torch.load(model_path, weights_only=False)
        self.num_nodes = ckpt["num_nodes"]
        self.hidden_dim = ckpt["hidden_dim"]
        self.num_relations = ckpt.get("num_relations", NUM_SEVERITIES)
        self.mol_node_ids = ckpt.get("mol_node_ids", [])
        self.model = DDIModel(
            num_nodes=self.num_nodes,
            num_relations=self.num_relations,
            hidden_dim=self.hidden_dim,
        )
        self.model.load_state_dict(ckpt["model_state"])
        self.model.eval()

        self.graph = torch.load(os.path.join(PROCESSED_DIR, "ddi_graph.pt"), weights_only=False)
        self.edge_index = self.graph.edge_index
        self.edge_type = getattr(self.graph, "edge_type", torch.zeros(self.edge_index.size(1), dtype=torch.long))
        self._node_embeddings = None

    @property
    def node_embeddings(self):
        if self._node_embeddings is None:
            with torch.no_grad():
                mol_batch, mol_ids = self._build_mol_batch()
                if mol_ids:
                    self._node_embeddings = self.model(
                        self.edge_index, self.edge_type,
                        mol_data=mol_batch,
                        mol_node_ids=torch.tensor(mol_ids, dtype=torch.long),
                    )
                else:
                    self._node_embeddings = self.model(self.edge_index, self.edge_type)
        return self._node_embeddings

    def _build_mol_batch(self):
        smiles_list = self.graph.smiles
        graphs = []
        ids = []
        for idx, smi in enumerate(smiles_list):
            g = smiles_to_mol_graph(smi)
            if g is not None:
                graphs.append(g)
                ids.append(idx)
        if not graphs:
            return None, []
        return Batch.from_data_list(graphs), ids

    def _embedding_for_smiles(self, smiles):
        g = smiles_to_mol_graph(smiles)
        if g is None:
            return None
        batch = Batch.from_data_list([g])
        with torch.no_grad():
            emb = self.model.encode_molecules(batch)
        return emb.squeeze(0)

    def _resolve_drug(self, name):
        key = name.lower().strip()
        canonical = NAME_ALIASES.get(key, key)
        if key in COMMON_SMILES:
            smi = COMMON_SMILES[key]
        else:
            smi = None
        for did, info in self.smiles_cache.items():
            cached_name = (info.get("name") or "").strip().lower()
            if cached_name == key or cached_name == canonical:
                smi = smi or info.get("smiles", "")
                if did in self.drug_idx:
                    return self.drug_idx[did], None
        if smi:
            emb = self._embedding_for_smiles(smi)
            return None, emb
        return None, None

    def predict_pair(self, drug_a, drug_b):
        idx_a, emb_a = self._resolve_drug(drug_a)
        idx_b, emb_b = self._resolve_drug(drug_b)
        with torch.no_grad():
            emb = self.node_embeddings
            if idx_a is not None:
                ea = emb[idx_a]
            else:
                ea = emb_a if emb_a is not None else emb.mean(0)
            if idx_b is not None:
                eb = emb[idx_b]
            else:
                eb = emb_b if emb_b is not None else emb.mean(0)
            feat = torch.cat([ea, eb], dim=-1).unsqueeze(0)
            logits = self.model.link_head(feat).squeeze(0)
            probs = torch.softmax(logits, dim=-1)
            pred_class = int(probs.argmax().item())
            interaction_prob = float((1.0 - probs[0]).item())
            if pred_class == 0:
                return 0.0, None, interaction_prob
            severity_idx = pred_class - 1
            severity = SEVERITY_LABELS.get(severity_idx, "Moderate")
            return interaction_prob, severity, interaction_prob

    def predict_interactions(self, drug_names, threshold=0.5):
        interactions = []
        n = len(drug_names)
        for i in range(n):
            for j in range(i + 1, n):
                prob, severity, _ = self.predict_pair(drug_names[i], drug_names[j])
                if prob >= threshold and severity is not None:
                    interactions.append({
                        "drug_a": drug_names[i],
                        "drug_b": drug_names[j],
                        "probability": round(prob, 4),
                        "severity": severity,
                        "type": "Pharmacological interaction",
                    })
        return interactions

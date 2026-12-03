import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import RGCNConv
from molecular_encoder import MolecularGNN

MOLECULAR_DIM = 128
EMBEDDING_DIM = 128
NUM_SEVERITIES = 3


class DDIModel(nn.Module):
    def __init__(self, num_nodes, num_relations=NUM_SEVERITIES, hidden_dim=128, molecular_dim=MOLECULAR_DIM):
        super().__init__()
        self.num_nodes = num_nodes
        self.num_relations = num_relations
        self.molecular_dim = molecular_dim
        self.hidden_dim = hidden_dim

        self.mol_encoder = MolecularGNN(output_dim=molecular_dim)
        self.mol_proj = nn.Linear(molecular_dim, hidden_dim)
        self.id_embedding = nn.Embedding(num_nodes, hidden_dim)

        self.conv1 = RGCNConv(hidden_dim, hidden_dim, num_relations)
        self.conv2 = RGCNConv(hidden_dim, hidden_dim, num_relations)

        num_classes = num_relations + 1
        self.link_head = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, num_classes),
        )

    def forward(self, edge_index, edge_type, mol_data=None, mol_node_ids=None):
        x = self.id_embedding.weight.clone()
        if mol_data is not None and mol_node_ids is not None and len(mol_node_ids) > 0:
            mol_emb = self.mol_encoder(mol_data)
            mol_emb = self.mol_proj(mol_emb)
            x[mol_node_ids] = mol_emb
        x = self.conv1(x, edge_index, edge_type).relu()
        x = F.dropout(x, p=0.2, training=self.training)
        x = self.conv2(x, edge_index, edge_type)
        return x

    def predict_link(self, node_embeddings, drug_a_idx, drug_b_idx):
        feat = torch.cat([node_embeddings[drug_a_idx], node_embeddings[drug_b_idx]], dim=-1)
        return self.link_head(feat)

    def encode_molecules(self, mol_batch):
        return self.mol_proj(self.mol_encoder(mol_batch))

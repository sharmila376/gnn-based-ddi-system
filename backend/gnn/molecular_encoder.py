import torch
import torch.nn as nn
from torch_geometric.nn import GCNConv, global_mean_pool
from rdkit import Chem
from torch_geometric.data import Data, Batch

ATOM_FEATURE_DIM = 9


def smiles_to_mol_graph(smiles):
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    node_feats = []
    for atom in mol.GetAtoms():
        node_feats.append([
            atom.GetAtomicNum(),
            atom.GetDegree(),
            atom.GetTotalNumHs(),
            atom.GetFormalCharge(),
            atom.GetNumRadicalElectrons(),
            int(atom.GetIsAromatic()),
            atom.GetHybridization().real if hasattr(atom.GetHybridization(), 'real') else int(atom.GetHybridization()),
            int(atom.IsInRing()),
            len(atom.GetNeighbors()),
        ])
    edge_index = []
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        edge_index.append([i, j])
        edge_index.append([j, i])
    x = torch.tensor(node_feats, dtype=torch.float)
    if not edge_index:
        edge_index = torch.zeros((2, 0), dtype=torch.long)
    else:
        edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
    return Data(x=x, edge_index=edge_index)


class MolecularGNN(nn.Module):
    def __init__(self, hidden_dim=64, output_dim=128):
        super().__init__()
        self.conv1 = GCNConv(ATOM_FEATURE_DIM, hidden_dim)
        self.conv2 = GCNConv(hidden_dim, hidden_dim)
        self.conv3 = GCNConv(hidden_dim, output_dim)
        self.bn1 = nn.BatchNorm1d(hidden_dim)
        self.bn2 = nn.BatchNorm1d(hidden_dim)

    def forward(self, data):
        x, edge_index, batch = data.x, data.edge_index, data.batch
        x = self.bn1(self.conv1(x, edge_index).relu())
        x = self.bn2(self.conv2(x, edge_index).relu())
        x = self.conv3(x, edge_index)
        x = global_mean_pool(x, batch)
        return x

from rdkit import Chem
import torch
from torch_geometric.data import Data

def smiles_to_graph(smiles: str):
    """
    Converts a SMILES string into a molecular graph for GNN input.
    Nodes = Atoms, Edges = Bonds.
    """
    mol = Chem.MolFromSmiles(smiles)
    if not mol:
        return None
    
    # Node features (e.g., atomic number)
    node_feats = []
    for atom in mol.GetAtoms():
        node_feats.append([atom.GetAtomicNum()])
    
    # Edge index (bonds)
    edge_index = []
    for bond in mol.GetBonds():
        i = bond.GetBeginAtomIdx()
        j = bond.GetEndAtomIdx()
        edge_index.append([i, j])
        edge_index.append([j, i]) # Undirected graph
        
    x = torch.tensor(node_feats, dtype=torch.float)
    edge_index = torch.tensor(edge_index, dtype=torch.long).t().contiguous()
    
    return Data(x=x, edge_index=edge_index)

# Example usage:
# graph = smiles_to_graph("CC(=O)Oc1ccccc1C(=O)O") # Aspirin

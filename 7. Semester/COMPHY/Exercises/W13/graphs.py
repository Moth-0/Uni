import matplotlib.pyplot as plt
import torch
from torch_geometric.data import Data
from torch_geometric.nn import MessagePassing
from torch_geometric.utils import add_self_loops

def elements_for_random_graph(num_nodes):
    cutoff = 2.5
    box_size = 10
    positions = []
    for i in range(num_nodes):
        new_position = torch.rand(1, 2) * box_size
        if len(positions) > 0:
            all_positions = torch.vstack(positions)
            while torch.any(torch.cdist(all_positions, new_position) < 0.75 * cutoff) or \
                    torch.all(torch.cdist(all_positions, new_position) > cutoff):
                new_position = torch.rand(1, 2) * box_size
        positions.append(new_position)
    positions = torch.vstack(positions)
    edge_index = []
    for i in range(len(positions)):
        for j in range(len(positions)):
            edge_index.append([i, j])
    edge_index = torch.tensor(edge_index, dtype=torch.int64).T.reshape(2, -1)
    return edge_index, positions

def get_sorted_eigenvalues(graph):
    num_nodes = graph.num_nodes
    adj = torch.zeros((num_nodes, num_nodes), dtype=torch.float32)
    adj[graph.edge_index[0], graph.edge_index[1]] = 1.0
    return torch.linalg.eigvalsh(adj)


def graphs_identical(g1, g2, tol=1e-5):
    if g1.num_nodes != g2.num_nodes:
        return False
    eig1 = get_sorted_eigenvalues(g1)
    eig2 = get_sorted_eigenvalues(g2)
    return bool(torch.allclose(eig1, eig2, atol=tol))

def keep_short_edges(edge_index, positions, cutoff=2.5):
    src, dst = edge_index
    distances = torch.norm(positions[src] - positions[dst], dim=1)
    mask = distances < cutoff
    return edge_index[:, mask]

def random_graph(num_nodes):
    edge, pos = elements_for_random_graph(num_nodes)
    edge_idx = keep_short_edges(edge, pos)
    graph = Data(pos=pos, edge_index=edge_idx)
    return graph

def plot_graph(
    ax,
    graph,
    show_labels=True,
    node_size=900,
    vmin=0,
    vmax=10,
    edge_colors=("black", "tab:red", "tab:green", "tab:orange", "tab:purple"),
):
    if ax is None:
        _, ax = plt.subplots(figsize=(4, 4))

    # Use graph.pos if available (W13B); otherwise fall back to graph.x (Exercise A)
    has_attrs = graph.x is not None
    pos = graph.pos.detach().cpu().numpy()
    edge_index = graph.edge_index.detach().cpu().numpy()
    edge_type = getattr(graph, "edge_type", None)
    if edge_type is not None:
        edge_type = edge_type.detach().cpu().numpy()

    # Draw edges (skip self-loops visually)
    for k, (i, j) in enumerate(edge_index.T):
        if i < j:
            if edge_type is None:
                color = "black"
                linestyle = "-"
                lw = 2.0
            else:
                et = int(edge_type[k])
                color = edge_colors[et % len(edge_colors)]
                linestyle = "-" if et == 0 else "--"
                lw = 2.0 if et == 0 else 1.5

            ax.plot(
                [pos[i, 0], pos[j, 0]],
                [pos[i, 1], pos[j, 1]],
                color=color,
                linestyle=linestyle,
                linewidth=lw,
                zorder=1,
            )

    # Color nodes by attribute if available, else uniform blue (Exercise A)
    if has_attrs:
        vals = graph.x.detach().cpu().numpy().squeeze()
        ax.scatter(
            pos[:, 0], pos[:, 1],
            s=node_size, c=vals, cmap="coolwarm", vmin=vmin, vmax=vmax,
            edgecolor="black", linewidth=1.5, zorder=2,
        )
    else:
        ax.scatter(
            pos[:, 0], pos[:, 1],
            s=node_size, facecolor="blue",
            edgecolor="black", linewidth=1.5, zorder=2,
        )

    if show_labels:
        for idx, (x, y) in enumerate(pos):
            label = f"{float(graph.x[idx].item()):.1f}" if has_attrs else str(idx)
            ax.text(
                x, y, label,
                ha="center", va="center", color="white",
                fontsize=11, fontweight="bold", zorder=3,
            )

    ax.margins(0.15)
    ax.set_xticks([])
    ax.set_yticks([])
    return ax
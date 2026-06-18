import torch
from torch.utils.data import DataLoader, TensorDataset
from uv_model import UVQualityNet

def train_model(uv_data, labels, epochs=5):

    dataset = TensorDataset(
        torch.tensor(uv_data, dtype=torch.float32),
        torch.tensor(labels, dtype=torch.float32)
    )

    loader = DataLoader(dataset, batch_size=32, shuffle=True)

    model = UVQualityNet()
    optim = torch.optim.Adam(model.parameters(), lr=0.001)
    loss_fn = torch.nn.BCELoss()

    for epoch in range(epochs):
        for uv, label in loader:
            pred = model(uv)
            loss = loss_fn(pred, label.unsqueeze(1))
            optim.zero_grad()
            loss.backward()
            optim.step()

        print(f"Epoch {epoch+1}, Loss: {loss.item()}")

    torch.save(model.state_dict(), "uv_quality_model.pt")

if __name__ == "__main__":
    print("This script trains the UV model. Import train_model() in another script to run it.")


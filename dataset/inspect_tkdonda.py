from datasets import load_dataset
ds = load_dataset('tkdonda/indian-fashion-apparel-instruct', split='train', streaming=True)
row = next(iter(ds))
print("keys:", list(row.keys()))
for k, v in row.items():
    print(f"  {k}: {type(v).__name__} = {str(v)[:150]}")

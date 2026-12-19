"""One full Peters hot-affine SAC group with a row-blocked Q input layer."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

HOT = "hot_delta12p5"
SEEDS = (11, 22, 33, 44, 55)


def row_blocks(layer, x):
    import torch
    if tuple(layer.weight.shape) != (512, 29) or layer.bias is None:
        raise ValueError("expected the critic observation-action layer")
    return torch.cat([torch.nn.functional.linear(x, w, b)
                      for w, b in zip(layer.weight.split(16), layer.bias.split(16))], dim=-1)


def train(args):
    import torch
    from peters_sac import train_and_test
    args.source, args.output = args.source.resolve(), args.output.resolve()
    sys.path.insert(0, str(args.source))
    from src.evaluation.fig4 import manifest
    from scripts import train_actors

    name = f"affine_{args.seed}_{HOT}"
    policy, = (p for p in manifest()["policies"] if p["id"] == name)
    original = torch.nn.Linear.forward

    def forward(layer, x):
        if (layer.in_features, layer.out_features) == (29, 512):
            return row_blocks(layer, x)
        return original(layer, x)

    main = train_actors.main

    def training_only():
        with patch.object(torch.nn.Linear, "forward", forward):
            main()

    with patch.object(train_actors, "main", training_only):
        train_and_test(args, policy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, choices=SEEDS, required=True)
    train(parser.parse_args())

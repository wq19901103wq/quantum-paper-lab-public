"""Native training probes and same-seed recovery of a nonfinite ensemble member."""
import argparse
from pathlib import Path
import json
import math

import torch
from ensemble_selection_train import base, data, verify, save_json


def replay(work, condition, seed, index, duration, retry=False):
    from ml.loss import RMSELoss
    folder = work/f"{condition}-{seed}"
    if retry:
        trials = [json.loads((folder/f"trial-{i:02}.json").read_text()) for i in range(20)]
        winner = min((i for i,t in enumerate(trials) if t["stop"] != "pruned"),
                     key=lambda i: trials[i]["validation_rmse"][-1])
        members = [json.loads((folder/f"member-{i:02}.json").read_text()) for i in range(index)]
        row = dict(params=trials[winner]["params"], seed=seed*1000+100+index)
        assert duration == trials[winner]["epochs"]
        assert all(m["params"] == row["params"] and m["epochs"] == duration for m in members)
    else:
        row = json.loads((folder/f"member-{index:02}.json").read_text())
    params = row["params"]
    x, y = data(condition, "train")
    vx, vy = data(condition, "val")
    torch.manual_seed(row["seed"])
    net = base.network(params, True)
    if retry:
        base.CACHE = work
        probe = base.probe(net.hidden_layers[0], x[:16], base.load_kernel())
    betas = (params["beta1"], params["beta2"])
    opt = torch.optim.Adam(net.parameters(), lr=params["lr"], betas=betas)
    metric, loss = RMSELoss(), torch.nn.GaussianNLLLoss()
    values = []
    for epoch in range(duration):
        net.train()
        for ix in torch.randperm(len(x)).split(params["batch_size"]):
            opt.zero_grad(set_to_none=True)
            out = net(x[ix])
            value = loss(out[:, :1], y[ix], out[:, 1:])
            value.backward()
            opt.step()
        net.eval()
        with torch.inference_mode():
            pred = torch.cat([net(b)[:, :1] for b in vx.split(512)])
            values.append(metric(pred, vy).item())
            print(condition, epoch+1, values[-1], flush=True)
        if not math.isfinite(values[-1]):
            raise ValueError("nonfinite native retry", epoch+1)
    if retry:
        file = folder/f"member-{index:02}.pt"
        torch.save(net.state_dict(), file)
        row.update(stop="budget", epochs=duration, validation_rmse=values, probe=probe,
                   updates=duration*math.ceil(32000/params["batch_size"]), weights_sha256=base.sha(file),
                   implementation="native retry after nonfinite accelerated validation")
        return dict(condition=condition, seed=seed, winner=winner, trials=trials, members=members+[row],
                    failed_attempt=dict(index=index, seed=row["seed"], epoch=15, validation="nan",
                                        updates=15*math.ceil(32000/params["batch_size"])))
    return dict(condition=condition, member=index, seed=row["seed"], native=values,
                accelerated=row["validation_rmse"][:duration])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--retry", action="store_true")
    args = parser.parse_args()
    verify()
    base.setup_worker()
    if args.retry:
        # Separate file. Never turn this into an accelerated cache hit.
        save_json(args.work/"feature-260122/retry.json",
                  replay(args.work, "feature", 260122, 9, 33, retry=True))
    else:
        save_json(args.output/"native-training.json", [replay(args.work, "clean", 260121, 0, 3),
                                                  replay(args.work, "feature", 260122, 2, 6)])

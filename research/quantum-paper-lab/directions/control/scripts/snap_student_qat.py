"""Run the eight QKeras precisions on a single Table 3 student, with fixed KD targets."""
import argparse
import json
from pathlib import Path

import numpy as np

from qudit_snap_quantize import build_qat_model, evaluate_coefficients, keras, snap_operators, tf
from snap_student import DATA, SEED, STUDENT


def run(folder, bits, extra_sign=False, repeat=0):
    """固定蒸馏权重与标签，比较直接量化与完成 50 轮训练后的验证集最优模型。"""
    tf.keras.utils.set_random_seed(SEED+bits+repeat)
    with np.load(folder/'distilled.npz') as d:
        x = (d['angles'][:, None]/np.pi).astype('float32')
        c, s = d['center'], d['scale']
        y = ((d['targets']-c)/s).astype('float32')
        train, dev = d['order'][:8000], d['order'][8000:9000]
        model, _ = build_qat_model(STUDENT, bits, [d[f'w{i}'] for i in range(0, 20, 2)],
                                   [d[f'w{i}'] for i in range(1, 20, 2)], extra_sign=extra_sign)
    if model.count_params() != 1608:
        raise ValueError("Table 3 parameter count mismatch")
    with np.load(DATA/'dataset.npz') as d:
        test = d['angles'][d['test']]
    angles = np.r_[test, np.random.default_rng(20261221).uniform(-np.pi, np.pi, 1000),
                   np.linspace(-np.pi, np.pi, 100)]
    inputs = (angles[:, None]/np.pi).astype('float32')
    operators = snap_operators()
    errors = {}

    def score(stage):
        """从同一次前向计算中切出测试、新随机角和图示网格三组分数。"""
        theta = np.asarray(model(inputs, training=False), dtype=float)*s+c
        error, _ = evaluate_coefficients(theta, angles, operators)
        errors[stage] = error
        return {split: dict(mean=float(e.mean()), maximum=float(e.max()))
                for split, e in zip(('test','holdout','figure'), np.split(error, [1000, 2000]))}

    ptq = score('ptq')
    schedule = keras.optimizers.schedules.ExponentialDecay(1e-3, 50*250-1, .01)
    model.compile(optimizer=keras.optimizers.legacy.Adam(schedule), loss='mse')
    # Patience exceeds the budget: keep the validation optimum after all 50 epochs.
    tracker = keras.callbacks.EarlyStopping(patience=51, restore_best_weights=True)
    history = model.fit(x[train], y[train], validation_data=(x[dev], y[dev]),
                        epochs=50, batch_size=32, verbose=0,
                        callbacks=[tracker])
    model.set_weights(tracker.best_weights)
    losses = history.history['val_loss']
    if len(losses) != 50 or not np.all(np.isfinite(losses)):
        raise ValueError("Incomplete optimization")
    best = int(np.argmin(losses))
    restored = float(model.evaluate(x[dev], y[dev], batch_size=32, verbose=0))
    if not np.isclose(restored, losses[best], rtol=1e-5, atol=1e-8):
        raise ValueError((restored, losses[best]))
    record = dict(bits=bits, extra_sign=extra_sign, ptq=ptq, qat=score('qat'), best_epoch=best+1, val_loss=losses)
    stem = ('fractional' if extra_sign else 'bits') + f'-{bits}'
    if repeat:
        stem += f'-repeat{repeat}'
    np.savez_compressed(folder/f'{stem}.npz', **errors)
    (folder/f'{stem}.json').write_text(json.dumps(record, indent=2, allow_nan=False)+'\n')
    print(bits, record['qat']['test'], flush=True)
    keras.backend.clear_session()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--bits', type=int, nargs='+', choices=range(1, 9), default=range(1, 9))
    parser.add_argument('--extra-sign', action='store_true', help='Count the sign separately (diagnostic only).')
    parser.add_argument('--repeat', type=int, choices=range(5), default=0, help='4-bit seed offset')
    args = parser.parse_args()
    if args.repeat and (args.bits != [4] or args.extra_sign):
        parser.error('Repeats only apply to the primary 4-bit run.')
    for k in args.bits:
        run(args.folder, k, args.extra_sign, args.repeat)

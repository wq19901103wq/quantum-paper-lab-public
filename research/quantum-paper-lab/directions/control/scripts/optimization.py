"""六种现成优化器的适配层与统一函数调用预算。

输入为 [-3,3]^dimension 无量纲向量，目标越小越好；初始化也占预算。
只比较合成函数接入行为，不把此排名解释为冷原子实验结果。
"""
import bayes_opt
import cma
import numpy as np
import pyswarms as ps
from scipy import optimize
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern


# Explicit computational profile for the noisy synthetic comparison. These are
# local settings, not the 2023 paper's FMFN defaults or its noise-aware NEI method.
EI_PROFILE = dict(initial_points=8, refit_every=25, n_random=1024,
                  n_l_bfgs_b=2, xi=0., alpha=1e-6, n_restarts_optimizer=0,
                  kernel='isotropic Matern(nu=2.5)', normalize_y=True)


def run_bayesian_ei(objective, seed):
    """用 bayes_opt 的 EI 与 sklearn GP 最小化目标，返回值保存在 objective.trace。

    每次观测重建后验，每 25 次才重新拟合核超参数；继承上次拟合的核。
    normalize_y 防止原子数尺度导致数值失衡。alpha 是归一化目标上的固定
    数值 nugget，不使用真实噪声值或 noiseless oracle，也不声称实现 NEI。
    """
    names = [f'x{i:02d}' for i in range(objective.dimension)]
    acquisition = bayes_opt.acquisition.ExpectedImprovement(xi=EI_PROFILE['xi'],
                                                           random_state=seed)
    search = bayes_opt.BayesianOptimization(
        f=None, pbounds=dict.fromkeys(names, (-3., 3.)),
        acquisition_function=acquisition, random_state=seed, verbose=0,
        allow_duplicate_points=True)
    gp = GaussianProcessRegressor(kernel=Matern(nu=2.5),
        alpha=EI_PROFILE['alpha'], normalize_y=True, random_state=seed,
        n_restarts_optimizer=EI_PROFILE['n_restarts_optimizer'])
    initial = min(EI_PROFILE['initial_points'], objective.budget)
    for step in range(objective.budget):
        if step < initial:
            x = search.space.random_sample()
        else:
            gp.optimizer = ('fmin_l_bfgs_b' if
                (step - initial) % EI_PROFILE['refit_every'] == 0 else None)
            gp.fit(search.space.params, search.space.target)
            gp.kernel = gp.kernel_  # Retain learned hyperparameters between fits.
            x = acquisition.suggest(gp, search.space, fit_gp=False,
                n_random=EI_PROFILE['n_random'], n_l_bfgs_b=EI_PROFILE['n_l_bfgs_b'])
        search.register(params=dict(zip(names, x)), target=-objective(x))


class BudgetExhausted(Exception):
    """已耗尽目标函数调用预算；适配器正常结束搜索的显式信号。"""
    pass


class Objective:
    """带调用预算与最优值轨迹的无噪声合成目标，供六种优化器共用。"""
    def __init__(self, name, budget=64, dimension=10):
        """选择函数名、调用预算及向量维数；默认 64 次、10 维，边界固定为 [-3,3]。"""
        self.name, self.budget, self.dimension = name, budget, dimension
        self.trace = []

    def value(self, x):
        """计算 Rosenbrock 或 Rastrigin 标量损失，不占预算；仅供数值核对。"""
        if self.name == 'rosenbrock':
            return float(optimize.rosen(x))
        return float(10*len(x) + np.sum(x*x - 10*np.cos(2*np.pi*x)))

    def __call__(self, x):
        """计一次目标调用，校验维数/有限性/边界并保存最优值轨迹；预算已满时抛错。"""
        if len(self.trace) >= self.budget:
            raise BudgetExhausted
        x = np.asarray(x)
        assert x.shape == (self.dimension,) and np.isfinite(x).all()
        assert (np.abs(x) <= 3+1e-10).all(), 'optimizer violated bounds'
        y = self.value(x)
        assert np.isfinite(y)
        self.trace.append(dict(call=len(self.trace)+1, x=x.tolist(), value=y,
                               best=min(y, self.trace[-1]['best']) if self.trace else y))
        return y


def run(method, objective, seed, *, initial_mean=None, sigma0=1.):
    # All objective calls, including initialization, count against the budget.
    """按方法名调用 SciPy、CMA、PySwarms 或 bayes_opt；所有初始化调用计入同一预算。

    统一最小化，BayesianOptimization 内部最大化故取负。seed 固定各库 RNG；
    调用方处理 BudgetExhausted；批量方法按 8 个候选一组，最后一批可中断。
    CMA 可从已保存的 initial_mean 起步，并指定 sigma0；已记入 trace 的初值占预算。
    bayesian 保留原库默认策略；bayesian_ei 使用上方显式 EI 计算配置。"""
    rng = np.random.default_rng(seed)
    np.random.seed(seed)  # PySwarms uses NumPy's legacy RNG.
    n, budget = objective.dimension, objective.budget
    bounds = [(-3., 3.)]*n
    if method == 'random':
        for _ in range(budget):
            objective(rng.uniform(-3, 3, n))
    elif method == 'simplex':
        optimize.minimize(objective, rng.uniform(-3, 3, n), method='Nelder-Mead',
                          bounds=bounds, options={'maxfev': budget, 'xatol': 0., 'fatol': 0.})
    elif method == 'differential_evolution':
        optimize.differential_evolution(objective, bounds, seed=seed, popsize=1,
                                        maxiter=budget, polish=False, tol=0., atol=0.)
    elif method == 'cma_es':
        mean = rng.uniform(-2, 2, n) if initial_mean is None else initial_mean
        strategy = cma.CMAEvolutionStrategy(mean, sigma0,
                    {'bounds': [-3, 3], 'popsize': 8, 'seed': seed, 'verbose': -9})
        for _ in range((budget-len(objective.trace)+7)//8):
            xs = strategy.ask()
            strategy.tell(xs, [objective(x) for x in xs])
    elif method == 'particle_swarm':
        swarm = ps.single.GlobalBestPSO(n_particles=8, dimensions=n,
                  options={'c1': .5, 'c2': .3, 'w': .9},
                  bounds=(np.full(n, -3.), np.full(n, 3.)))
        swarm.optimize(lambda xs: np.array([objective(x) for x in xs]),
                       iters=(budget+7)//8, verbose=False)
    elif method == 'bayesian_ei':
        run_bayesian_ei(objective, seed)
    elif method == 'bayesian':
        names = [f'x{i:02d}' for i in range(n)]
        search = bayes_opt.BayesianOptimization(
            f=lambda **kw: -objective(np.array([kw[k] for k in names])),
            pbounds=dict.fromkeys(names, (-3., 3.)), random_state=seed, verbose=0,
            allow_duplicate_points=True)
        search.maximize(init_points=8, n_iter=budget-8)
    else:
        raise ValueError(method)


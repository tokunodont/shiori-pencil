"""Register drawing operations separately from the chosen order."""


class Harness:
    def __init__(self, canvas):
        self.canvas = canvas
        self.steps = {}
        self.orders = {}
        self.history = []

    def step(self, name, *, after=()):
        def register(fn):
            if name in self.steps:
                raise ValueError(f"Duplicate step {name}")
            if not callable(fn):
                raise TypeError(f"Step {name} needs a callable")
            requires = (after,) if isinstance(after, str) else tuple(after)
            self.steps[name] = (fn, requires)
            return fn

        return register

    def preset(self, name, order):
        self.orders[name] = self.validate(order)

    def validate(self, order):
        if isinstance(order, str):
            if order not in self.orders:
                raise ValueError(f"Unknown preset {order}")
            order = self.orders[order]
        plan = tuple(order)
        seen = set()
        for key in plan:
            if key in seen or key not in self.steps:
                raise ValueError(f"Unknown or duplicate step {key}")
            missing = set(self.steps[key][1]) - seen
            if missing:
                raise ValueError(f"{key} requires {sorted(missing)} first")
            seen.add(key)
        if seen != self.steps.keys():
            raise ValueError(f"Missing steps {sorted(self.steps.keys() - seen)}")
        return plan

    def run(self, order, *, until=None, on_step=None):
        plan = self.validate(order)
        if until is not None and until not in plan:
            raise ValueError(until)
        self.history = []
        for name in plan:
            self.steps[name][0](self.canvas)
            self.history.append(name)
            if on_step:
                on_step(name, self.canvas)
            if name == until:
                break
        return self.canvas

    def select(self, *names):
        if not names:
            raise ValueError("Choose at least one preset")
        selected = tuple(dict.fromkeys(names))
        for name in selected:
            self.validate(name)
        return selected

    def run_many(self, *names, output, runner):
        """Validate the batch first. Runner owns each fresh canvas and recorder."""
        import re
        from pathlib import Path

        root = Path(output).resolve()
        selected = self.select(*names)
        for name in selected:
            if not re.fullmatch(r"[\w][\w.-]*", name) or (root / name).is_symlink():
                raise ValueError(name)
        if len({n.casefold() for n in selected}) != len(selected):
            raise ValueError("Output collision")
        results = {}
        for name in selected:
            folder = root / name
            folder.mkdir(parents=True, exist_ok=True)
            results[name] = runner(name, folder)
        return results

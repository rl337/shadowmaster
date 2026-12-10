class ShadowmasterError(Exception):
    """Base error for user-facing failures (bad plans, unknown ids, bad params)."""


class PlanError(ShadowmasterError):
    pass


class VerbError(ShadowmasterError):
    pass

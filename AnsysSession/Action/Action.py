from abc import ABC, abstractmethod


class ActionFailed(RuntimeError):
    """An action (or a step of a procedure) returned a non-zero status from run()."""


class AnsysAction(ABC):
    """One step performed on a Session's active design.

    Every read and change goes through ``self.session``, the only way into AEDT.
    An action that produces something leaves it in ``self.result``.
    """

    SUCCESS = 0
    FAILURE = 1

    def __init__(self, session, label="actionx"):
        self.session = session
        self.label = label
        self.error = None  # what went wrong when act() returns a non-zero status
        self.result = None  # what act() produced, if anything

    @abstractmethod
    def act(self) -> int:
        """Perform the action and return its exit status (SUCCESS, or non-zero on failure)."""

    def run(self):
        """act(), then ``self.result``; raises ActionFailed naming the failed step instead of returning a status."""
        if self.act() != self.SUCCESS:
            failed = getattr(self, "failed", None) or self
            raise ActionFailed(f"{failed.label} failed: {self.error}")
        return self.result

    def save_changes(self):
        """Save the project; returns SUCCESS or FAILURE."""
        try:
            self.session.save()
        except RuntimeError as e:
            self.error = str(e)
            return self.FAILURE
        return self.SUCCESS
    
    def is_skippable(self):
        return False
    
class SkippableAction(AnsysAction):
    """An action that can be skipped if it fails."""

    def is_skippable(self):
        return True

class RetryAction(AnsysAction):
    """Retry one action in place. Exhaustion stops its dependent steps."""

    def __init__(self, action, max_attempts=3):
        super().__init__(action.session, action.label)
        if max_attempts < 1:
            raise ValueError("max_attempts must be positive")
        self.action = action
        self.max_attempts = max_attempts
        self.attempts = 0

    def act(self):
        self.result = self.error = None
        for self.attempts in range(1, self.max_attempts + 1):
            self.action.error = None
            try:
                if self.action.act() == self.SUCCESS:
                    self.result = self.action.result
                    self.error = None
                    return self.SUCCESS
                self.error = self.action.error or "Action returned a failure status"
            except Exception as error:
                self.error = f"{type(error).__name__}: {error}"
            print(f"{self.label} attempt {self.attempts}/{self.max_attempts} failed: {self.error}", flush=True)
        return self.FAILURE

class AnsysProcedure(AnsysAction):
    """Actions on the same Session that must run in order; stops at the first failure."""

    def __init__(self, actions, session, label="procedure"):
        super().__init__(session, label)
        self.actions = list(actions)
        self.failed = None  # the action that failed, if any

    def act(self):
        failure_count = 0
        for action in self.actions:
            try:
                status = action.act()
            except Exception as e:  # e.g. an AedtError inside the step: record which step failed
                action.error = f"{type(e).__name__}: {e}"
                status = self.FAILURE
            if status != self.SUCCESS:
                if action.is_skippable():
                    print(f"Warning: {action.label} failed but is skippable: {action.error}")
                    print(f"The error message is {action.error}. The procedure will continue to run the next steps.")
                    failure_count += 1
                    continue
                self.failed, self.error = action, action.error
                return status
        if failure_count:
            print(f"Warning: {failure_count} skippable steps failed in {self.label}.")
        return self.SUCCESS

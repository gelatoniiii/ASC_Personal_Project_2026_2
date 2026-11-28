"""Process-local login failure tracking for the week 4 submission."""

from threading import RLock
from time import monotonic

WINDOW_SECONDS = 600
LOCK_SECONDS = 600
MAX_TRACKED_KEYS = 4096


class AttemptBucket:
    def __init__(self, scope, threshold, capacity):
        self.scope = scope
        self.threshold = threshold
        self.capacity = capacity
        self.entries = {}

    def restriction(self, key, now):
        entry = self.entries.get(key)
        if entry is not None:
            return max(0, entry[2] - now), ''
        if len(self.entries) >= self.capacity:
            return min(entry[1] for entry in self.entries.values()) - now, '_capacity'
        return 0, ''

    def record_failure(self, key, now):
        previous = self.entries.get(key, ((), 0, 0))
        failures = [stamp for stamp in previous[0] if stamp > now - WINDOW_SECONDS]
        failures.append(now)
        started = len(failures) >= self.threshold
        blocked_until = now + LOCK_SECONDS if started else 0
        self.entries[key] = (failures, max(now + WINDOW_SECONDS, blocked_until), blocked_until)
        return started

    def clear(self, key):
        self.entries.pop(key, None)


class LoginLimits:
    def __init__(self, clock=monotonic, capacity=MAX_TRACKED_KEYS):
        self.clock = clock
        self.lock = RLock()
        self.accounts = AttemptBucket('account', 5, capacity)
        self.addresses = AttemptBucket('ip', 30, capacity)

    def expire(self, now):
        for bucket in (self.accounts, self.addresses):
            expired = [key for key, entry in bucket.entries.items() if entry[1] <= now]
            for key in expired:
                del bucket.entries[key]

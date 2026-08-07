from datetime import datetime
from typing import Optional

import pandas as pd


class SnapshotStore:
    """
    Mutable singleton holding the latest successfully refreshed DataFrames.
    Fields are updated in-place (not replaced) so all modules that imported
    this object always see the latest data — replacing the object reference
    via `global` only updates the local module's reference, not all importers.

    Python's GIL makes individual attribute assignment atomic at the bytecode
    level, so no explicit lock is needed for this read/write pattern.
    """

    def __init__(self):
        self.prompts_df: pd.DataFrame = pd.DataFrame()
        self.reviews_df: pd.DataFrame = pd.DataFrame()
        self.last_refreshed_at: Optional[datetime] = None

    def update(self, prompts_df: pd.DataFrame, reviews_df: pd.DataFrame):
        """
        Atomically updates both DataFrames and the refresh timestamp.
        Both are assigned before any request can read a half-updated state
        — assignment in CPython is atomic at the bytecode level (STORE_ATTR
        is a single opcode), so no request sees fresh prompts with stale reviews.
        """
        self.prompts_df = prompts_df
        self.reviews_df = reviews_df
        self.last_refreshed_at = datetime.now()


# Module-level singleton — imported by both refresh_job.py and routers/analytics.py.
# All callers hold a reference to THIS object, so in-place updates via .update()
# are visible everywhere without needing to re-import or use global.
current_snapshot = SnapshotStore()
"""fix_telegram_id_and_chat_id_types

Revision ID: 7c08d3bf2501
Revises: 8fd495a1b143
Create Date: 2025-08-04 22:06:51.717464

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c08d3bf2501'
down_revision: Union[str, None] = '8fd495a1b143'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

"""fix_telegram_id_and_chat_id_types

Revision ID: c4866670b658
Revises: 7c08d3bf2501
Create Date: 2025-08-04 22:21:24.209952

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4866670b658'
down_revision: Union[str, None] = '7c08d3bf2501'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

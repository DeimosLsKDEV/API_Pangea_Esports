"""seed_lol_position_roles

Revision ID: 371e12b9723a
Revises: e83f3ce8e886
Create Date: 2026-03-25 00:42:54.645459

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '371e12b9723a'
down_revision: Union[str, Sequence[str], None] = 'e83f3ce8e886'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


LOL_ROLES = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY']


def upgrade() -> None:
    role_table = sa.table('role', sa.column('name', sa.String))
    op.bulk_insert(role_table, [{'name': name} for name in LOL_ROLES])


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM role WHERE name IN :names").bindparams(
            sa.bindparam('names', value=tuple(LOL_ROLES), expanding=True)
        )
    )

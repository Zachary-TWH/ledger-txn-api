"""add account ownership

Revision ID: ad4f2c1b8e91
Revises: f2262a06691c
Create Date: 2026-12-07

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "ad4f2c1b8e91"
down_revision: Union[str, Sequence[str], None] = "f2262a06691c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("accounts", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_accounts_user_id_users",
        "accounts",
        "users",
        ["user_id"],
        ["id"],
    )
    op.create_index(
        "uq_accounts_external_owner",
        "accounts",
        ["owner_name"],
        unique=True,
        postgresql_where=sa.text("owner_name = 'EXTERNAL'"),
    )


def downgrade() -> None:
    op.drop_index("uq_accounts_external_owner", table_name="accounts")
    op.drop_constraint("fk_accounts_user_id_users", "accounts", type_="foreignkey")
    op.drop_column("accounts", "user_id")

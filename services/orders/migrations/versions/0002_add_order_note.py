"""Добавить необязательное примечание к заказу."""

import sqlalchemy as sa
from alembic import op

revision = "orders_0002"
down_revision = "orders_0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("note", sa.String(400), nullable=True))


def downgrade():
    with op.batch_alter_table("orders") as batch:
        batch.drop_column("note")

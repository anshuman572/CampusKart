"""add admin role

Revision ID: 0d26d546fb34
Revises: 609ff8cd1810
"""

from alembic import op
import sqlalchemy as sa

revision = '0d26d546fb34'
down_revision = '609ff8cd1810'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.add_column(
            sa.Column(
                'is_admin',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )


def downgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.drop_column('is_admin')
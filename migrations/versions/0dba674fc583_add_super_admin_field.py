"""add super admin field

Revision ID: 0dba674fc583
Revises: f503b88883f5
"""

from alembic import op
import sqlalchemy as sa


revision = '0dba674fc583'
down_revision = 'f503b88883f5'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.add_column(
            sa.Column(
                'is_super_admin',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )


def downgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.drop_column('is_super_admin')
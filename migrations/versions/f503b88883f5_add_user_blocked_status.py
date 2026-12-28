"""add user blocked status

Revision ID: f503b88883f5
Revises: 0d26d546fb34
"""

from alembic import op
import sqlalchemy as sa

revision = 'f503b88883f5'
down_revision = '0d26d546fb34'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.add_column(
            sa.Column(
                'is_blocked',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )


def downgrade():
    with op.batch_alter_table('user') as batch_op:
        batch_op.drop_column('is_blocked')
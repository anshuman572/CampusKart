"""Add product deleted status

Revision ID: ae636010be66
Revises: c59f287a15d3
Create Date: 2026-12-26 12:51:24.432627

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ae636010be66'
down_revision = 'c59f287a15d3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('product', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'is_deleted',
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False
            )
        )

    # ### end Alembic commands ###


def downgrade():
    with op.batch_alter_table('product', schema=None) as batch_op:
        batch_op.drop_column('is_deleted')
    # ### end Alembic commands ###

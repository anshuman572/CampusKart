"""Add product sold status

Revision ID: c59f287a15d3
Revises: 8fae24e1bad4
Create Date: 2026-12-26 12:27:44.552619

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c59f287a15d3'
down_revision = '8fae24e1bad4'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('product', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'is_sold',
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False
            )
        )

    # ### end Alembic commands ###


def downgrade():
    with op.batch_alter_table('product', schema=None) as batch_op:
        batch_op.drop_column('is_sold')
    # ### end Alembic commands ###

"""add profile image

Revision ID: 1874982f6929
Revises: ae636010be66
Create Date: 2026-12-26 17:15:41.156342

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1874982f6929'
down_revision = 'ae636010be66'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('profile_image', sa.String(length=200), nullable=True)
        )



    # ### end Alembic commands ###

def downgrade():
    with op.batch_alter_table('user', schema=None) as batch_op:
        batch_op.drop_column('profile_image')



    # ### end Alembic commands ###

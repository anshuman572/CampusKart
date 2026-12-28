"""Create initial user table"""

from alembic import op
import sqlalchemy as sa

revision = 'a00000000001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'user',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=False, unique=True),
        sa.Column('password', sa.String(length=200), nullable=False)
    )


def downgrade():
    op.drop_table('user')
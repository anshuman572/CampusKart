"""add notification and privacy preferences

Revision ID: a984a5e2851b
Revises: d48234e3e943
"""

from alembic import op
import sqlalchemy as sa

revision = 'a984a5e2851b'
down_revision = 'd48234e3e943'
branch_labels = None
depends_on = None


def upgrade():

    op.add_column(
        'user',
        sa.Column('notify_messages', sa.Boolean(), nullable=False, server_default=sa.true())
    )

    op.add_column(
        'user',
        sa.Column('notify_product_updates', sa.Boolean(), nullable=False, server_default=sa.true())
    )

    op.add_column(
        'user',
        sa.Column('notify_favourites', sa.Boolean(), nullable=False, server_default=sa.true())
    )

    op.add_column(
        'user',
        sa.Column('profile_public', sa.Boolean(), nullable=False, server_default=sa.true())
    )


def downgrade():

    op.drop_column('user', 'profile_public')
    op.drop_column('user', 'notify_favourites')
    op.drop_column('user', 'notify_product_updates')
    op.drop_column('user', 'notify_messages')
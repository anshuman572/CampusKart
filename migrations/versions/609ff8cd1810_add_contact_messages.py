"""add contact messages

Revision ID: 609ff8cd1810
Revises: a984a5e2851b
"""

from alembic import op
import sqlalchemy as sa

revision = '609ff8cd1810'
down_revision = 'a984a5e2851b'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'contact_message',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'user_id',
            sa.Integer(),
            sa.ForeignKey('user.id'),
            nullable=False
        ),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('email', sa.String(120), nullable=False),
        sa.Column('subject', sa.String(150), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column(
            'is_read',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        ),
        sa.Column(
            'created_at',
            sa.DateTime(),
            server_default=sa.func.now()
        )
    )


def downgrade():
    op.drop_table('contact_message')
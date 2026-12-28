"""Add Product model

Revision ID: 7b632dadc8bd
Revises: 1624e559c928
"""

from alembic import op
import sqlalchemy as sa


revision = '7b632dadc8bd'
down_revision = '1624e559c928'
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        'product',

        sa.Column('id', sa.Integer(), nullable=False),

        sa.Column('title', sa.String(length=150), nullable=False),

        sa.Column('price', sa.Float(), nullable=False),

        sa.Column('category', sa.String(length=100), nullable=False),

        sa.Column('description', sa.Text(), nullable=False),

        sa.Column('image', sa.String(length=200), nullable=True),

        sa.Column('seller_id', sa.Integer(), nullable=False),

        sa.ForeignKeyConstraint(
            ['seller_id'],
            ['user.id']
        ),

        sa.PrimaryKeyConstraint('id')
    )


def downgrade():

    op.drop_table('product')
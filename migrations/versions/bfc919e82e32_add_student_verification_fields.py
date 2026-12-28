"""Add student verification fields

Revision ID: bfc919e82e32
Revises: 
Create Date: 2026-12-25 13:37:24.358863

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bfc919e82e32'
down_revision = 'a00000000001'
branch_labels = None
depends_on = None


def upgrade():

    with op.batch_alter_table('user', schema=None) as batch_op:

        batch_op.add_column(
            sa.Column('phone_number', sa.String(length=15), nullable=True)
        )

        batch_op.add_column(
            sa.Column('roll_number', sa.String(length=50), nullable=True)
        )

        batch_op.add_column(
            sa.Column('semester', sa.String(length=20), nullable=True)
        )

        batch_op.add_column(
            sa.Column('email_verified', sa.Boolean(), nullable=False, server_default=sa.false())
        )

        batch_op.add_column(
            sa.Column('phone_verified', sa.Boolean(), nullable=False, server_default=sa.false())
        )

        batch_op.create_unique_constraint(
            'uq_user_roll_number', ['roll_number']
        )

        batch_op.create_unique_constraint(
            'uq_user_phone_number', ['phone_number']
        )

    # ### end Alembic commands ###


def downgrade():

    with op.batch_alter_table('user', schema=None) as batch_op:

        batch_op.drop_constraint(
            'uq_user_phone_number', type_='unique'
        )

        batch_op.drop_constraint(
            'uq_user_roll_number', type_='unique'
        )

        batch_op.drop_column('phone_verified')
        batch_op.drop_column('email_verified')
        batch_op.drop_column('semester')
        batch_op.drop_column('roll_number')
        batch_op.drop_column('phone_number')

    # ### end Alembic commands ###

"""Add email OTP fields

Revision ID: 041d237ade12
Revises: bfc919e82e32
"""

from alembic import op
import sqlalchemy as sa


revision = '041d237ade12'
down_revision = 'bfc919e82e32'
branch_labels = None
depends_on = None


def upgrade():

    with op.batch_alter_table('user', schema=None) as batch_op:

        batch_op.add_column(
            sa.Column('email_otp_hash', sa.String(length=64), nullable=True)
        )

        batch_op.add_column(
            sa.Column('email_otp_expiry', sa.Float(), nullable=True)
        )


def downgrade():

    with op.batch_alter_table('user', schema=None) as batch_op:

        batch_op.drop_column('email_otp_expiry')

        batch_op.drop_column('email_otp_hash')

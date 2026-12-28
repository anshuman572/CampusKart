"""Add change email OTP fields

Revision ID: d48234e3e943
Revises: bc319199ca5b
"""

from alembic import op
import sqlalchemy as sa


revision = 'd48234e3e943'
down_revision = 'bc319199ca5b'
branch_labels = None
depends_on = None


def upgrade():

    op.add_column(
        'user',
        sa.Column('pending_email', sa.String(120), nullable=True)
    )

    op.add_column(
        'user',
        sa.Column('change_email_otp_hash', sa.String(64), nullable=True)
    )

    op.add_column(
        'user',
        sa.Column('change_email_otp_expiry', sa.Float(), nullable=True)
    )


def downgrade():

    op.drop_column('user', 'change_email_otp_expiry')
    op.drop_column('user', 'change_email_otp_hash')
    op.drop_column('user', 'pending_email')
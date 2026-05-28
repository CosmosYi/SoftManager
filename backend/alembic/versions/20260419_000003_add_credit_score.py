"""add credit score to users

Revision ID: 20260419_000003
Revises: 20260415_000002
Create Date: 2026-04-19 14:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20260419_000003'
down_revision = '20260415_000002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 添加 credit_score 字段，默认值 100
    op.add_column('users', sa.Column('credit_score', sa.Integer(), nullable=False, server_default='100'))


def downgrade() -> None:
    # 删除 credit_score 字段
    op.drop_column('users', 'credit_score')

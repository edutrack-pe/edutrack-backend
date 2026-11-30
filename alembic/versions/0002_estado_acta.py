"""estado del acta de tutoría (RF-08)

Revision ID: 0002_estado_acta
Revises: 0001_inicial
Create Date: 2026-11-29 10:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


revision: str = '0002_estado_acta'
down_revision: Union[str, None] = '0001_inicial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Las actas existentes quedan «En Seguimiento».
    with op.batch_alter_table('actatutoria', schema=None) as batch_op:
        batch_op.add_column(sa.Column('estado', sqlmodel.sql.sqltypes.AutoString(length=20), nullable=False,
                                      server_default='En Seguimiento'))
    with op.batch_alter_table('actatutoria', schema=None) as batch_op:
        batch_op.alter_column('estado', server_default=None)


def downgrade() -> None:
    with op.batch_alter_table('actatutoria', schema=None) as batch_op:
        batch_op.drop_column('estado')

"""Añadir identidad y estado a ejecuciones existentes.

Revision ID: 20261127_01
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "20261127_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("evaluations")}
    for name, length in (("run_id", 40), ("trace_id", 40), ("state", 20),
                         ("service_version", 40), ("model_version", 64),
                         ("instance_id", 120)):
        if name not in existing:
            op.add_column("evaluations", sa.Column(name, sa.String(length), nullable=True))
    indexes = {index["name"] for index in inspector.get_indexes("evaluations")}
    if "ix_evaluations_run_id" not in indexes:
        op.create_index("ix_evaluations_run_id", "evaluations", ["run_id"])
    log_columns = {column["name"] for column in inspector.get_columns("agent_logs")}
    if "trace_id" not in log_columns:
        op.add_column("agent_logs", sa.Column("trace_id", sa.String(40), nullable=True))


def downgrade():
    with op.batch_alter_table("agent_logs") as batch:
        batch.drop_column("trace_id")
    with op.batch_alter_table("evaluations") as batch:
        batch.drop_index("ix_evaluations_run_id")
        for name in ("instance_id", "model_version", "service_version", "state", "trace_id", "run_id"):
            batch.drop_column(name)

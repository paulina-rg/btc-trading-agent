"""015.A control and evidence; earlier migrations unchanged."""

import sqlalchemy as sa
from alembic import op

revision = "b015a0000001"
down_revision = "b01410000001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "agent_test_provenance",
        sa.Column("simulation_id", sa.Text(), primary_key=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.CheckConstraint("kind = 'CONTROLLED_015A'", name="test_only"),
    )
    op.create_table(
        "agent_controls",
        sa.Column("portfolio_id", sa.Text(), primary_key=True),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("policy_hash", sa.String(64), nullable=False),
        sa.Column("recovery_error", sa.String(), nullable=True),
        sa.Column("cooldown", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["portfolio_id"], ["broker_accounts.portfolio_id"]),
        sa.CheckConstraint("generation >= 0", name="generation"),
    )
    op.create_table(
        "agent_evidence",
        sa.Column("evidence_id", sa.Text(), primary_key=True),
        sa.Column("portfolio_id", sa.Text(), nullable=False),
        sa.Column("run_id", sa.Text(), nullable=True),
        sa.Column("at", sa.Text(), nullable=False),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["portfolio_id"], ["broker_accounts.portfolio_id"]),
        sa.ForeignKeyConstraint(["run_id"], ["agent_runs.run_id"]),
    )
    op.create_index(
        "ix_agent_evidence_history",
        "agent_evidence",
        ["portfolio_id", "at", "evidence_id"],
    )


def downgrade():
    # Destructive for new evidence: supported only on disposable test DBs.
    op.drop_index("ix_agent_evidence_history", table_name="agent_evidence")
    op.drop_table("agent_evidence")
    op.drop_table("agent_controls")
    op.drop_table("agent_test_provenance")

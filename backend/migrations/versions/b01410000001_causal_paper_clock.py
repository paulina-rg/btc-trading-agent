"""Persistent controlled temporal state; previous revisions remain immutable."""

import sqlalchemy as sa
from alembic import op

revision = "b01410000001"
down_revision = "b01400000001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "broker_clocks",
        sa.Column("portfolio_id", sa.Text(), nullable=False),
        sa.Column("effective_at", sa.Text(), nullable=False),
        sa.Column("processed_interval_end", sa.Text(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("portfolio_id", name="pk_broker_clocks"),
        sa.ForeignKeyConstraint(
            ["portfolio_id"],
            ["broker_accounts.portfolio_id"],
            name="fk_broker_clocks_portfolio_id_broker_accounts",
        ),
        sa.CheckConstraint("revision >= 0", name="ck_broker_clocks_clock_revision"),
    )
    op.create_table(
        "broker_signal_phases",
        sa.Column("phase_id", sa.Text(), nullable=False),
        sa.Column("portfolio_id", sa.Text(), nullable=False),
        sa.Column("request_id", sa.Text(), nullable=False),
        sa.Column("decision_request", sa.JSON(), nullable=False),
        sa.Column("state_hash", sa.String(64), nullable=False),
        sa.Column("quote", sa.JSON(), nullable=True),
        sa.Column("recorded_at", sa.Text(), nullable=False),
        sa.Column("bound_at", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("phase_id", name="pk_broker_signal_phases"),
        sa.UniqueConstraint("request_id", name="uq_broker_signal_phases_request_id"),
        sa.ForeignKeyConstraint(
            ["portfolio_id"],
            ["broker_accounts.portfolio_id"],
            name="fk_broker_signal_phases_portfolio_id_broker_accounts",
        ),
    )
    # No financial history changes. Legacy equality has no reconstructed phase.
    op.execute("""
        INSERT INTO broker_clocks
            (portfolio_id, effective_at, processed_interval_end, revision, evidence)
        SELECT a.portfolio_id,
            max(p.updated_at, a.changed_at,
                coalesce((SELECT max(r.effective_at) FROM broker_receipts r
                    WHERE r.portfolio_id = a.portfolio_id), p.updated_at),
                coalesce((SELECT s.changed_at FROM agent_state s
                    WHERE s.portfolio_id = a.portfolio_id), p.updated_at)),
            NULL, 0, '{"kind":"LEGACY"}'
        FROM broker_accounts a JOIN portfolios p ON p.portfolio_id = a.portfolio_id
    """)


def downgrade():
    op.drop_table("broker_signal_phases")
    op.drop_table("broker_clocks")

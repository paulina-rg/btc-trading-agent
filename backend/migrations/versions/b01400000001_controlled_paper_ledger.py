"""Additive controlled paper ledger. Downgrade drops its financial evidence.

Revision ID: b01400000001
Revises: e958db89272a
"""

from alembic import op

revision = "b01400000001"
down_revision = "e958db89272a"
branch_labels = None
depends_on = None

# Static SQLite DDL captured at 014; independent of future ORM definitions.
DDL = (
    """CREATE TABLE broker_accounts (
	portfolio_id TEXT NOT NULL, 
	identity JSON NOT NULL, 
	replay_status VARCHAR, 
	changed_at TEXT NOT NULL, 
	blocked_reason VARCHAR, 
	CONSTRAINT pk_broker_accounts PRIMARY KEY (portfolio_id), 
        CONSTRAINT ck_broker_accounts_broker_status CHECK (replay_status IS NULL OR
replay_status IN ('STOPPED','PAUSED','RUNNING')),
        CONSTRAINT fk_broker_accounts_portfolio_id_portfolios FOREIGN
KEY(portfolio_id) REFERENCES portfolios (portfolio_id)
)""",
    """CREATE TABLE broker_daily (
	portfolio_id TEXT NOT NULL, 
	utc_day DATE NOT NULL, 
	evidence JSON NOT NULL, 
	CONSTRAINT pk_broker_daily PRIMARY KEY (portfolio_id, utc_day), 
        CONSTRAINT fk_broker_daily_portfolio_id_broker_accounts FOREIGN
KEY(portfolio_id) REFERENCES broker_accounts (portfolio_id)
)""",
    """CREATE TABLE broker_receipts (
	request_id TEXT NOT NULL, 
	portfolio_id TEXT NOT NULL, 
	request_hash VARCHAR(64) NOT NULL, 
	request JSON NOT NULL, 
	result JSON NOT NULL, 
	authorization JSON, 
	order_id TEXT, 
	origin VARCHAR NOT NULL, 
	side VARCHAR, 
	effective_at TEXT NOT NULL, 
	recorded_at TEXT NOT NULL, 
	quantity TEXT NOT NULL, 
	price TEXT NOT NULL, 
	gross TEXT NOT NULL, 
	commission TEXT NOT NULL, 
	slippage TEXT NOT NULL, 
	realized_pnl TEXT NOT NULL, 
	CONSTRAINT pk_broker_receipts PRIMARY KEY (request_id), 
        CONSTRAINT ck_broker_receipts_broker_side CHECK (side IS NULL OR side IN
('BUY','SELL')),
        CONSTRAINT ck_broker_receipts_broker_origin CHECK (origin IN
('SIGNAL_ENTRY','SIGNAL_EXIT','STOP_LOSS','TAKE_PROFIT','PROTECTION','VALUATION')),
        CONSTRAINT fk_broker_receipts_portfolio_id_broker_accounts FOREIGN
KEY(portfolio_id) REFERENCES broker_accounts (portfolio_id),
	CONSTRAINT uq_broker_receipts_order_id UNIQUE (order_id), 
        CONSTRAINT fk_broker_receipts_order_id_paper_orders FOREIGN KEY(order_id)
REFERENCES paper_orders (order_id)
)""",
    """CREATE INDEX ix_broker_receipt_history ON broker_receipts (portfolio_id,
effective_at, recorded_at)""",
    """CREATE TABLE broker_positions (
	position_id TEXT NOT NULL, 
	portfolio_id TEXT NOT NULL, 
	opening_id TEXT NOT NULL, 
	closing_id TEXT, 
	protection JSON NOT NULL, 
	entry_total_cost TEXT NOT NULL, 
	opened_at TEXT NOT NULL, 
	recorded_at TEXT NOT NULL, 
	CONSTRAINT pk_broker_positions PRIMARY KEY (position_id), 
        CONSTRAINT fk_broker_positions_portfolio_id_broker_accounts FOREIGN
KEY(portfolio_id) REFERENCES broker_accounts (portfolio_id),
	CONSTRAINT uq_broker_positions_opening_id UNIQUE (opening_id), 
        CONSTRAINT fk_broker_positions_opening_id_broker_receipts FOREIGN
KEY(opening_id) REFERENCES broker_receipts (request_id),
	CONSTRAINT uq_broker_positions_closing_id UNIQUE (closing_id), 
        CONSTRAINT fk_broker_positions_closing_id_broker_receipts FOREIGN
KEY(closing_id) REFERENCES broker_receipts (request_id)
)""",
    """CREATE UNIQUE INDEX uq_broker_open_position ON broker_positions
(portfolio_id) WHERE closing_id IS NULL""",
)


def upgrade():
    for statement in DDL:
        op.execute(statement)


def downgrade():
    for table in (
        "broker_positions",
        "broker_receipts",
        "broker_daily",
        "broker_accounts",
    ):
        op.drop_table(table)

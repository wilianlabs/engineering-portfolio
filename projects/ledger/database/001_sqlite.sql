
CREATE TABLE audit (
	id VARCHAR(36) NOT NULL,
	at DATETIME NOT NULL,
	actor VARCHAR(50) NOT NULL,
	action VARCHAR(50) NOT NULL,
	entity_id VARCHAR(36) NOT NULL,
	detail TEXT NOT NULL,
	PRIMARY KEY (id)
)


-- statement --

CREATE TABLE categories (
	id VARCHAR(36) NOT NULL,
	name VARCHAR(120) NOT NULL,
	kind VARCHAR(10) NOT NULL,
	PRIMARY KEY (id),
	CHECK (kind IN ('income','expense')),
	UNIQUE (name)
)


-- statement --

CREATE TABLE institutions (
	id VARCHAR(36) NOT NULL,
	name VARCHAR(120) NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (name)
)


-- statement --

CREATE TABLE accounts (
	id VARCHAR(36) NOT NULL,
	name VARCHAR(120) NOT NULL,
	institution_id VARCHAR(36),
	kind VARCHAR(24) NOT NULL,
	currency VARCHAR(3) NOT NULL,
	credit_limit BIGINT NOT NULL,
	PRIMARY KEY (id),
	CHECK (credit_limit >= 0),
	CHECK (kind IN ('checking','investment','card','liability','income','expense','equity')),
	UNIQUE (name),
	FOREIGN KEY(institution_id) REFERENCES institutions (id)
)


-- statement --

CREATE TABLE journals (
	id VARCHAR(36) NOT NULL,
	"key" VARCHAR(128) NOT NULL,
	date DATE NOT NULL,
	description VARCHAR(500) NOT NULL,
	kind VARCHAR(16) NOT NULL,
	category_id VARCHAR(36),
	reversal_of VARCHAR(36),
	created_at DATETIME NOT NULL,
	sealed BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	UNIQUE ("key"),
	FOREIGN KEY(category_id) REFERENCES categories (id),
	UNIQUE (reversal_of),
	FOREIGN KEY(reversal_of) REFERENCES journals (id)
)


-- statement --

CREATE TABLE import_batches (
	id VARCHAR(36) NOT NULL,
	account_id VARCHAR(36) NOT NULL,
	digest VARCHAR(64) NOT NULL,
	filename VARCHAR(255) NOT NULL,
	raw BLOB NOT NULL,
	profile VARCHAR(30) NOT NULL,
	mapping TEXT NOT NULL,
	created_at DATETIME NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (account_id, digest),
	FOREIGN KEY(account_id) REFERENCES accounts (id)
)


-- statement --

CREATE TABLE postings (
	id VARCHAR(36) NOT NULL,
	journal_id VARCHAR(36) NOT NULL,
	account_id VARCHAR(36) NOT NULL,
	amount BIGINT NOT NULL,
	PRIMARY KEY (id),
	CHECK (amount <> 0),
	FOREIGN KEY(journal_id) REFERENCES journals (id),
	FOREIGN KEY(account_id) REFERENCES accounts (id)
)


-- statement --

CREATE TABLE statement_rows (
	id VARCHAR(36) NOT NULL,
	batch_id VARCHAR(36) NOT NULL,
	account_id VARCHAR(36) NOT NULL,
	fingerprint VARCHAR(64) NOT NULL,
	date DATE NOT NULL,
	description VARCHAR(500) NOT NULL,
	amount BIGINT NOT NULL,
	source TEXT NOT NULL,
	duplicate_candidate BOOLEAN NOT NULL,
	journal_id VARCHAR(36),
	PRIMARY KEY (id),
	UNIQUE (account_id, fingerprint),
	FOREIGN KEY(batch_id) REFERENCES import_batches (id),
	FOREIGN KEY(account_id) REFERENCES accounts (id),
	FOREIGN KEY(journal_id) REFERENCES journals (id)
)


-- statement --
CREATE TRIGGER protect_journals_update BEFORE UPDATE ON journals WHEN OLD.sealed = 1 BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_journals_delete BEFORE DELETE ON journals BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_postings_update BEFORE UPDATE ON postings BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_postings_delete BEFORE DELETE ON postings BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_audit_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_audit_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_import_batches_update BEFORE UPDATE ON import_batches BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER protect_import_batches_delete BEFORE DELETE ON import_batches BEGIN SELECT RAISE(ABORT, 'Immutable financial record'); END;
-- statement --
CREATE TRIGGER posting_closed BEFORE INSERT ON postings WHEN (SELECT sealed FROM journals WHERE id=NEW.journal_id)=1 BEGIN SELECT RAISE(ABORT,'Journal sealed'); END;
-- statement --
CREATE TRIGGER journal_close BEFORE UPDATE OF sealed ON journals WHEN NEW.sealed=1 AND ((SELECT count(*) FROM postings WHERE journal_id=NEW.id)<2 OR (SELECT coalesce(sum(amount),0) FROM postings WHERE journal_id=NEW.id)<>0) BEGIN SELECT RAISE(ABORT,'Unbalanced journal'); END;
-- statement --
CREATE TRIGGER journal_open BEFORE INSERT ON journals WHEN NEW.sealed=1 BEGIN SELECT RAISE(ABORT,'Create open then seal'); END;
-- statement --
CREATE TRIGGER row_preserved BEFORE UPDATE ON statement_rows WHEN NEW.batch_id<>OLD.batch_id OR NEW.account_id<>OLD.account_id OR NEW.fingerprint<>OLD.fingerprint OR NEW.date<>OLD.date OR NEW.amount<>OLD.amount OR NEW.description<>OLD.description OR NEW.source<>OLD.source OR NEW.duplicate_candidate<>OLD.duplicate_candidate OR (OLD.journal_id IS NOT NULL AND NEW.journal_id IS NOT OLD.journal_id) BEGIN SELECT RAISE(ABORT,'Source row immutable'); END;
-- statement --
CREATE TRIGGER row_no_delete BEFORE DELETE ON statement_rows BEGIN SELECT RAISE(ABORT,'Source row immutable'); END;
-- statement --
CREATE UNIQUE INDEX uq_reconciled_posting ON statement_rows (account_id, journal_id) WHERE journal_id IS NOT NULL

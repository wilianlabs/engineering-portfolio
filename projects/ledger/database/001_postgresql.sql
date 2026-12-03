
CREATE TABLE audit (
	id VARCHAR(36) NOT NULL,
	at TIMESTAMP WITH TIME ZONE NOT NULL,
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
	key VARCHAR(128) NOT NULL,
	date DATE NOT NULL,
	description VARCHAR(500) NOT NULL,
	kind VARCHAR(16) NOT NULL,
	category_id VARCHAR(36),
	reversal_of VARCHAR(36),
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	sealed BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (key),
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
	raw BYTEA NOT NULL,
	profile VARCHAR(30) NOT NULL,
	mapping TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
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
CREATE FUNCTION bc_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Immutable financial record'; END $$
-- statement --
CREATE TRIGGER protect_postings BEFORE UPDATE OR DELETE ON postings FOR EACH ROW EXECUTE FUNCTION bc_immutable()
-- statement --
CREATE TRIGGER protect_audit BEFORE UPDATE OR DELETE ON audit FOR EACH ROW EXECUTE FUNCTION bc_immutable()
-- statement --
CREATE TRIGGER protect_import_batches BEFORE UPDATE OR DELETE ON import_batches FOR EACH ROW EXECUTE FUNCTION bc_immutable()
-- statement --
CREATE FUNCTION bc_journal_guard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Immutable journal'; END IF;
        IF TG_OP='INSERT' THEN IF NEW.sealed THEN RAISE EXCEPTION 'Create open then seal'; END IF; RETURN NEW; END IF;
        IF OLD.sealed THEN RAISE EXCEPTION 'Journal sealed'; END IF;
        IF NEW.sealed AND ((SELECT count(*) FROM postings WHERE journal_id=NEW.id)<2 OR (SELECT coalesce(sum(amount),0) FROM postings WHERE journal_id=NEW.id)<>0) THEN RAISE EXCEPTION 'Unbalanced journal'; END IF;
        RETURN NEW; END $$
-- statement --
CREATE TRIGGER journal_guard BEFORE INSERT OR UPDATE OR DELETE ON journals FOR EACH ROW EXECUTE FUNCTION bc_journal_guard()
-- statement --
CREATE FUNCTION bc_posting_guard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        PERFORM id FROM journals WHERE id=NEW.journal_id FOR UPDATE;
        IF (SELECT sealed FROM journals WHERE id=NEW.journal_id) THEN RAISE EXCEPTION 'Journal sealed'; END IF; RETURN NEW; END $$
-- statement --
CREATE TRIGGER posting_guard BEFORE INSERT ON postings FOR EACH ROW EXECUTE FUNCTION bc_posting_guard()
-- statement --
CREATE FUNCTION bc_row_guard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Source row immutable'; END IF;
        IF (to_jsonb(NEW)-'journal_id') IS DISTINCT FROM (to_jsonb(OLD)-'journal_id') OR (OLD.journal_id IS NOT NULL AND NEW.journal_id IS DISTINCT FROM OLD.journal_id) THEN RAISE EXCEPTION 'Source row immutable'; END IF;
        RETURN NEW; END $$
-- statement --
CREATE TRIGGER row_guard BEFORE UPDATE OR DELETE ON statement_rows FOR EACH ROW EXECUTE FUNCTION bc_row_guard()
-- statement --
CREATE FUNCTION bc_require_sealed() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
        IF NOT (SELECT sealed FROM journals WHERE id=NEW.id) THEN RAISE EXCEPTION 'Journal must be sealed before commit'; END IF; RETURN NULL; END $$
-- statement --
CREATE CONSTRAINT TRIGGER journal_sealed AFTER INSERT ON journals DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION bc_require_sealed()
-- statement --
CREATE UNIQUE INDEX uq_reconciled_posting ON statement_rows (account_id, journal_id) WHERE journal_id IS NOT NULL

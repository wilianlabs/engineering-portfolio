CREATE UNIQUE INDEX uq_journal_account ON postings(journal_id,account_id);
-- statement --
CREATE INDEX ix_posting_account ON postings(account_id,journal_id);
-- statement --
CREATE FUNCTION bc_minor_units() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
IF NEW.amount=0 OR NEW.amount>99999999999999 OR NEW.amount < -99999999999999 THEN RAISE EXCEPTION 'Minor units outside limit'; END IF;
RETURN NEW; END $$;
-- statement --
CREATE TRIGGER posting_minor_units BEFORE INSERT ON postings FOR EACH ROW EXECUTE FUNCTION bc_minor_units();
-- statement --
CREATE FUNCTION bc_account_identity() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
IF (NEW.kind IS DISTINCT FROM OLD.kind OR NEW.currency IS DISTINCT FROM OLD.currency) AND EXISTS(SELECT 1 FROM postings WHERE account_id=OLD.id) THEN RAISE EXCEPTION 'Account with history has immutable nature/currency'; END IF;
RETURN NEW; END $$;
-- statement --
CREATE TRIGGER account_identity BEFORE UPDATE OF kind,currency ON accounts FOR EACH ROW EXECUTE FUNCTION bc_account_identity();
-- statement --
CREATE FUNCTION bc_currency_guard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
IF NEW.sealed AND (SELECT count(DISTINCT a.currency) FROM postings p JOIN accounts a ON a.id=p.account_id WHERE p.journal_id=NEW.id)<>1 THEN RAISE EXCEPTION 'Journal currencies differ'; END IF;
RETURN NEW; END $$;
-- statement --
CREATE TRIGGER journal_currency BEFORE UPDATE OF sealed ON journals FOR EACH ROW EXECUTE FUNCTION bc_currency_guard();
-- statement --
CREATE FUNCTION bc_match_guard() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
IF NOT EXISTS(SELECT 1 FROM import_batches b WHERE b.id=NEW.batch_id AND b.account_id=NEW.account_id) THEN RAISE EXCEPTION 'Statement account differs from batch'; END IF;
IF NEW.journal_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM journals j JOIN postings p ON p.journal_id=j.id WHERE j.id=NEW.journal_id AND j.sealed AND p.account_id=NEW.account_id AND p.amount=NEW.amount) THEN RAISE EXCEPTION 'Invalid reconciliation'; END IF;
RETURN NEW; END $$;
-- statement --
CREATE TRIGGER row_match BEFORE INSERT OR UPDATE OF journal_id ON statement_rows FOR EACH ROW EXECUTE FUNCTION bc_match_guard();

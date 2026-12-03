CREATE UNIQUE INDEX uq_journal_account ON postings(journal_id,account_id);
-- statement --
CREATE INDEX ix_posting_account ON postings(account_id,journal_id);
-- statement --
CREATE TRIGGER posting_integer BEFORE INSERT ON postings
WHEN typeof(NEW.amount)<>'integer' OR NEW.amount=0 OR NEW.amount>99999999999999 OR NEW.amount < -99999999999999
BEGIN SELECT RAISE(ABORT,'Integer minor units required'); END;
-- statement --
CREATE TRIGGER account_identity BEFORE UPDATE OF kind,currency ON accounts
WHEN (NEW.kind<>OLD.kind OR NEW.currency<>OLD.currency) AND EXISTS(SELECT 1 FROM postings WHERE account_id=OLD.id)
BEGIN SELECT RAISE(ABORT,'Account with history has immutable nature/currency'); END;
-- statement --
CREATE TRIGGER journal_currency BEFORE UPDATE OF sealed ON journals
WHEN NEW.sealed=1 AND (SELECT count(DISTINCT a.currency) FROM postings p JOIN accounts a ON a.id=p.account_id WHERE p.journal_id=NEW.id)<>1
BEGIN SELECT RAISE(ABORT,'Journal currencies differ'); END;
-- statement --
CREATE TRIGGER row_batch_identity BEFORE INSERT ON statement_rows
WHEN NOT EXISTS(SELECT 1 FROM import_batches b WHERE b.id=NEW.batch_id AND b.account_id=NEW.account_id)
BEGIN SELECT RAISE(ABORT,'Statement account differs from batch'); END;
-- statement --
CREATE TRIGGER row_match_update BEFORE UPDATE OF journal_id ON statement_rows
WHEN NEW.journal_id IS NOT NULL AND NOT EXISTS(
SELECT 1 FROM journals j JOIN postings p ON p.journal_id=j.id WHERE j.id=NEW.journal_id AND j.sealed=1 AND p.account_id=NEW.account_id AND p.amount=NEW.amount)
BEGIN SELECT RAISE(ABORT,'Invalid reconciliation'); END;
-- statement --
CREATE TRIGGER row_match_insert BEFORE INSERT ON statement_rows
WHEN NEW.journal_id IS NOT NULL AND NOT EXISTS(
SELECT 1 FROM journals j JOIN postings p ON p.journal_id=j.id WHERE j.id=NEW.journal_id AND j.sealed=1 AND p.account_id=NEW.account_id AND p.amount=NEW.amount)
BEGIN SELECT RAISE(ABORT,'Invalid reconciliation'); END;

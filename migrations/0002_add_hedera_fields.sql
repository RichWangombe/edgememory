-- Add Hedera proof fields to memories table
ALTER TABLE IF EXISTS memories
  ADD COLUMN IF NOT EXISTS hedera_topic_id TEXT NULL,
  ADD COLUMN IF NOT EXISTS hedera_message_seq BIGINT NULL,
  ADD COLUMN IF NOT EXISTS hedera_consensus_timestamp TIMESTAMPTZ NULL,
  ADD COLUMN IF NOT EXISTS hedera_meta_hash TEXT NULL;

-- 模型提案搜索（evolve --search）。只加表，不改已有的表。

CREATE TABLE search_packets (
    packet_id         TEXT PRIMARY KEY,         -- 输入包内容的摘要
    scope             TEXT NOT NULL,
    baseline_id       TEXT NOT NULL,
    dev_sha256        TEXT NOT NULL,            -- 开发段内容摘要
    body_json         TEXT NOT NULL,            -- 模型看到的去标识内容
    clusters_json     TEXT NOT NULL,            -- 聚类代号 → cluster_id，只留在本地
    created_at_utc    INTEGER NOT NULL
);

CREATE TABLE search_runs (
    search_id         TEXT PRIMARY KEY,
    scope             TEXT NOT NULL,
    baseline_id       TEXT NOT NULL,
    dev_sha256        TEXT NOT NULL,
    forward_sha256    TEXT NOT NULL,
    config_version    TEXT NOT NULL,
    status            TEXT NOT NULL,            -- RUNNING | DONE
    stop_reason       TEXT,
    summary_json      TEXT NOT NULL DEFAULT '{}',
    created_at_utc    INTEGER NOT NULL,
    updated_at_utc    INTEGER NOT NULL
);
CREATE INDEX search_runs_scope ON search_runs (scope, updated_at_utc);

CREATE TABLE search_calls (                     -- 每次程序调用模型的输入和回复
    call_id           INTEGER PRIMARY KEY,
    search_id         TEXT NOT NULL REFERENCES search_runs(search_id),
    stage             TEXT NOT NULL,            -- DRAFT | SELECT
    provider          TEXT NOT NULL,
    model_id          TEXT,                     -- 实际生成回复的模型；空 = 没有回复
    packet_id         TEXT NOT NULL REFERENCES search_packets(packet_id),
    prompt_sha256     TEXT NOT NULL,
    prompt_text       TEXT NOT NULL,
    reply_text        TEXT,
    error             TEXT,
    seconds           REAL,
    created_at_utc    INTEGER NOT NULL
);

CREATE TABLE search_trials (
    trial_id          TEXT PRIMARY KEY,
    search_id         TEXT NOT NULL REFERENCES search_runs(search_id),   -- 选中它的那次搜索
    scope             TEXT NOT NULL,
    baseline_id       TEXT NOT NULL,
    dev_sha256        TEXT NOT NULL,
    forward_sha256    TEXT NOT NULL,
    cluster_id        TEXT NOT NULL,
    track             TEXT NOT NULL,            -- PRUNING_DEFENSIVE | ALPHA_EXPANSION
    key               TEXT NOT NULL,
    to_json           TEXT NOT NULL,
    seq               INTEGER NOT NULL,         -- 筛选给出的先后
    status            TEXT NOT NULL,            -- SELECTED | DEV_REJECTED | DEV_PASSED | FORWARD_REJECTED
                                                -- | FORWARD_BUDGET_EXHAUSTED | PASSED | CANDIDATE | ERROR | ABANDONED
    reason            TEXT,
    dev_json          TEXT,                     -- 非空 = 开发段回放已完成，计入尝试数
    forward_json      TEXT,
    candidate_id      TEXT,
    created_at_utc    INTEGER NOT NULL,
    updated_at_utc    INTEGER NOT NULL,
    UNIQUE (baseline_id, key, to_json)
);
CREATE INDEX search_trials_count ON search_trials (scope, dev_sha256, track);

CREATE TABLE search_proposals (
    proposal_id       INTEGER PRIMARY KEY,
    scope             TEXT NOT NULL,
    baseline_id       TEXT NOT NULL,
    dev_sha256        TEXT NOT NULL,
    packet_id         TEXT NOT NULL REFERENCES search_packets(packet_id),
    search_id         TEXT,                     -- 网页导入的为空
    call_id           INTEGER REFERENCES search_calls(call_id),
    source            TEXT NOT NULL,            -- drafter | selector | chatgpt | gemini
    model_id          TEXT NOT NULL,
    verified          INTEGER NOT NULL,         -- 模型标识是否由程序核实；网页导入的为 0
    import_sha256     TEXT,
    cluster_id        TEXT,
    key               TEXT,
    to_json           TEXT,
    body_json         TEXT NOT NULL,
    status            TEXT NOT NULL,            -- VALID | REJECTED | SELECTED | NOT_SELECTED
    reason            TEXT,
    trial_id          TEXT REFERENCES search_trials(trial_id),
    created_at_utc    INTEGER NOT NULL,
    updated_at_utc    INTEGER NOT NULL
);
CREATE INDEX search_proposals_pool ON search_proposals (scope, baseline_id, status);
CREATE INDEX search_proposals_import ON search_proposals (source, import_sha256);

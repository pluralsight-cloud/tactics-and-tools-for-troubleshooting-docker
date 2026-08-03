CREATE TABLE IF NOT EXISTS items (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS processed_tasks (
    id SERIAL PRIMARY KEY,
    task_name TEXT NOT NULL,
    processed_by TEXT NOT NULL,
    processed_at TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO items (name) VALUES ('Sample Item 1'), ('Sample Item 2');

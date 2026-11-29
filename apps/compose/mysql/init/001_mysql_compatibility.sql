CREATE TABLE IF NOT EXISTS compatibility_orders (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    external_id VARCHAR(64) NOT NULL,
    status ENUM('new', 'paid', 'cancelled') NOT NULL DEFAULT 'new',
    total_cents INT UNSIGNED NOT NULL,
    payload JSON NOT NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    UNIQUE KEY uq_compatibility_orders_external_id (external_id),
    KEY idx_compatibility_orders_status_created (status, created_at),
    CONSTRAINT chk_compatibility_orders_total
        CHECK (total_cents >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_0900_ai_ci;

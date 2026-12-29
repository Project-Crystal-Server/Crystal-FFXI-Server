--
-- Speed check log, written by modules/crystal/cpp/speed_check.cpp. One row per warning or kick.
--
-- speed and updates_per_sec cover the last 10 position updates or fewer.
-- A very large largest_move is more likely a position hack than a sped-up emulator.
--
-- Note: This table preserves existing data during database updates.
--

CREATE TABLE IF NOT EXISTS `audit_speed` (
  `id`              bigint(20) unsigned  NOT NULL AUTO_INCREMENT,
  `charid`          int(10)    unsigned  NOT NULL,
  `zoneid`          smallint(5) unsigned NOT NULL DEFAULT 0,
  `action`          varchar(8)           NOT NULL,           -- Warning or Kick
  `enforced`        tinyint(1) unsigned  NOT NULL DEFAULT 0, -- 0 = log only, the player saw nothing
  `speed`           float                NOT NULL,           -- yalms per second over the window
  `speed_limit`     float                NOT NULL,           -- yalms per second, before tolerance
  `updates_per_sec` float                NOT NULL,
  `largest_move`    float                NOT NULL,           -- yalms, in one update
  `pos_x`           float                NOT NULL,
  `pos_y`           float                NOT NULL,
  `pos_z`           float                NOT NULL,
  `date`            int(10)    unsigned  NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_speed_char` (`charid`, `date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

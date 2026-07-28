# Homelab Backup Manager

A small Python backup utility for configuration files and diagnostic command output. It creates compressed archives, SHA-256 sidecars, retention cleanup, verification and safe restore.

## Create a backup

```bash
python homelab_backup.py backup samples/backup.toml
```

## Verify and restore

```bash
python homelab_backup.py verify backups/my-homelab-YYYYMMDD-HHMMSS.tar.gz
python homelab_backup.py restore backups/my-homelab-YYYYMMDD-HHMMSS.tar.gz restored/
```

Command execution uses an explicit argument list from the configuration and never invokes a shell. Review the configuration before running it with elevated privileges.

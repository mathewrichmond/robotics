#!/bin/bash
# Backup MCAP logs to remote storage

set -e

SOURCE_PATH=${MCAP_PATH:-./data/mcap}
BACKUP_DEST=${BACKUP_DEST:-s3://robotics-logs/$(hostname)}

echo "Backing up logs from $SOURCE_PATH to $BACKUP_DEST"

if [[ $BACKUP_DEST == s3://* ]]; then
    # S3 backup
    aws s3 sync $SOURCE_PATH $BACKUP_DEST --exclude "*.tmp"
elif [[ $BACKUP_DEST == smb://* ]] || [[ $BACKUP_DEST == //* ]]; then
    # SMB/NFS backup
    rsync -avz $SOURCE_PATH $BACKUP_DEST
else
    echo "Unsupported backup destination: $BACKUP_DEST"
    exit 1
fi

echo "Backup complete!"

#!/system/bin/sh
set -eu
MODDIR=${0%/*}
. "$MODDIR/guard.sh"
[ "$(id -u)" = 0 ] && p11_device || exit 1
if [ -f "$MODDIR/wifi-applied.txt" ]; then sh "$MODDIR/wifi-compat.sh" rollback; fi
sh "$MODDIR/identity.sh" rollback
sh "$MODDIR/pcs.sh" rollback
touch "$MODDIR/disable"
echo "Held. Reboot before OTA; check restored Wi-Fi flags and identity."

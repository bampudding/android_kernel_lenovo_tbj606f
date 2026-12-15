[ "${KSU:-false}" = true ] || abort "KernelSU required"
[ "${BOOTMODE:-false}" = true ] || abort "Install from running Android"
. "$MODPATH/guard.sh" || abort "Missing guard"
p11_identity && p11_services && p11_animation && p11_pcs && p11_wifi || abort "Unsupported ROM: revalidate hashes"
touch "$MODPATH/skip_mount" || abort "Unable to hold mounts"
set_perm_recursive "$MODPATH" 0 0 0755 0644
ui_print "No system mounts. Early identity, orientation and PCS check after reboot."
ui_print "Run wifi-compat.sh apply as authorized root to stage Wi-Fi flags."
ui_print "No automatic reboot."

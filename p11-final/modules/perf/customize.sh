[ "${KSU:-false}" = true ] && [ "${BOOTMODE:-false}" = true ] || abort "KernelSU running Android required"
. "$MODPATH/guard.sh" || abort "Missing guard"
p11_gpu_r13 && p11_art || abort "R13/#1519 ROM/APEX mismatch; held"
touch "$MODPATH/skip_mount" || abort "Mount hold failed"
set_perm_recursive "$MODPATH" 0 0 0755 0644
ui_print "Applying live scheduler and compiler budgets:"
sh "$MODPATH/tune.sh" | tee "$MODPATH/tune.log"
sh "$MODPATH/art-budget.sh" | tee "$MODPATH/art-budget.log"
ui_print "64-bit ART and UFFD capability correction at next boot. GL A/B opt-in only."

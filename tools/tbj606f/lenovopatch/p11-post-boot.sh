#!/vendor/bin/sh
# P11 device-only portion of LenovoPatch, without GPU tuning or a charging
# governor daemon. The kernel selects schedutil; respect a subsequent HAL
# decision to use a different governor or cap the maximum clock.

root=/

write_node() {
    node=$root$1
    [ -w "$node" ] || return 0
    if ! printf '%s\n' "$2" >"$node"; then
        log -t p11-lenovopatch "could not write $1"
    fi
}

profile_opp() {
    # Resolve OEM targets against the actual policy table and active cap.
    policy=$1 target=$2 mode=$3
    [ -r "$policy/scaling_available_frequencies" ] || return 1
    IFS= read -r cap <"$policy/scaling_max_freq" || return 1
    case "$cap" in ''|*[!0-9]*) return 1 ;; esac
    [ "$target" -le "$cap" ] || target=$cap
    floor= ceil=
    for freq in $(cat "$policy/scaling_available_frequencies"); do
        case "$freq" in ''|*[!0-9]*) continue ;; esac
        [ "$freq" -le "$cap" ] || continue
        if [ "$freq" -le "$target" ] && { [ -z "$floor" ] || [ "$freq" -gt "$floor" ]; }; then
            floor=$freq
        fi
        if [ "$freq" -ge "$target" ] && { [ -z "$ceil" ] || [ "$freq" -lt "$ceil" ]; }; then
            ceil=$freq
        fi
    done
    case "$mode" in
        min) value=${ceil:-$floor} ;;
        high) value=${floor:-$ceil} ;;
        *) return 1 ;;
    esac
    [ -n "$value" ] || return 1
    printf '%s\n' "$value"
}

p11_policy() {
    id=$1 up=$2 down=$3 min=$4 high=$5
    base=/sys/devices/system/cpu/cpufreq/policy$id
    pol=$root$base
    if ! IFS= read -r governor <"$pol/scaling_governor" || [ "$governor" != schedutil ]; then
        log -t p11-lenovopatch "policy$id not using schedutil; leave it untouched"
        return 1
    fi
    [ -d "$pol/schedutil" ] || return 1
    if ! floor_opp=$(profile_opp "$pol" "$min" min) ||
       ! high_opp=$(profile_opp "$pol" "$high" high); then
        log -t p11-lenovopatch "policy$id has no readable OPP table; leave it untouched"
        return 1
    fi
    [ "$high_opp" -ge "$floor_opp" ] || high_opp=$floor_opp
    write_node "$base/scaling_min_freq" "$floor_opp"
    write_node "$base/schedutil/up_rate_limit_us" "$up"
    write_node "$base/schedutil/down_rate_limit_us" "$down"
    # 85 is the existing Bengal OEM load threshold. LenovoPatch supplies
    # the cluster-specific clocks and hysteresis.
    write_node "$base/schedutil/hispeed_load" 85
    write_node "$base/schedutil/hispeed_freq" "$high_opp"
    write_node "$base/schedutil/pl" 1
    log -t p11-lenovopatch "policy$id: requested min=$floor_opp hispeed=$high_opp up=$up down=$down"
}

case "$(getprop ro.product.vendor.device)" in
    J606F|j606f|TB-J606F|tb-j606f) ;;
    *) exit 0 ;;
esac

p11_policy 0 1000 20000 300000 1305600 && little_ok=1
p11_policy 4 500 15000 1056000 1401600 && big_ok=1

# Keep short touch boosts, but use only real OPPs on both active policies.
if [ "${little_ok:-0}:${big_ok:-0}" = 1:1 ] &&
   little=$(profile_opp "$root/sys/devices/system/cpu/cpufreq/policy0" 1305600 high) &&
   big=$(profile_opp "$root/sys/devices/system/cpu/cpufreq/policy4" 1401600 high); then
    for boost in /sys/devices/system/cpu/cpu_boost /sys/module/cpu_boost/parameters; do
        [ -w "$root$boost/input_boost_freq" ] || continue
        write_node "$boost/input_boost_freq" "0:$little 4:$big"
        write_node "$boost/input_boost_ms" 400
        if IFS= read -r applied_ms <"$root$boost/input_boost_ms"; then
            log -t p11-lenovopatch "input boost: requested 400ms; applied ${applied_ms}ms"
        fi
        break
    done
fi

write_node /proc/sys/kernel/sched_boost 0
write_node /proc/sys/kernel/sched_upmigrate 85
write_node /proc/sys/kernel/sched_downmigrate 70
write_node /proc/sys/kernel/sched_walt_rotate_big_tasks 1
write_node /sys/module/lpm_levels/parameters/sleep_disabled N
write_node /sys/module/workqueue/parameters/power_efficient Y

for entry in top-app:0-7 foreground:0-6 background:0-2 system-background:0-3 restricted:0-3; do
    write_node "/dev/cpuset/${entry%:*}/cpus" "${entry#*:}"
done

# Match only the active Novatek interrupt that LenovoPatch tunes.
if [ -r "$root/proc/interrupts" ]; then
    awk -F: 'tolower($0) ~ /nvt-ts/ { gsub(/[[:space:]]/, "", $1); print $1 }' "$root/proc/interrupts" |
        while IFS= read -r irq; do
            case "$irq" in ''|*[!0-9]*) continue ;; esac
            write_node "/proc/irq/$irq/smp_affinity" f0
        done
fi

for dev in "$root"/sys/block/sd[a-z] "$root"/sys/block/mmcblk[0-9]; do
    [ -d "$dev/queue" ] || continue
    queue=/sys/block/${dev##*/}/queue
    if [ -r "$dev/queue/scheduler" ] &&
        grep -Eq '(^|[][[:space:]])noop([][[:space:]]|$)' "$dev/queue/scheduler"; then
        write_node "$queue/scheduler" noop
    fi
    for entry in read_ahead_kb:256 rq_affinity:2 nomerges:2 iostats:0 add_random:0; do
        write_node "$queue/${entry%:*}" "${entry#*:}"
    done
done

for entry in tcp_fastopen:3 tcp_slow_start_after_idle:0 tcp_ecn:1; do
    write_node "/proc/sys/net/ipv4/${entry%:*}" "${entry#*:}"
done
if grep -qw bbr "$root/proc/sys/net/ipv4/tcp_available_congestion_control" 2>/dev/null; then
    write_node /proc/sys/net/ipv4/tcp_congestion_control bbr
fi
for entry in swappiness:130 page-cluster:0 dirty_ratio:15 dirty_background_ratio:5 vfs_cache_pressure:80 watermark_boost_factor:0 compaction_proactiveness:0; do
    write_node "/proc/sys/vm/${entry%:*}" "${entry#*:}"
done

setprop vendor.post_boot.parsed 1

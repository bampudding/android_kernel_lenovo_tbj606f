/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef __TBJ606F_BATTERY_POLICY_H
#define __TBJ606F_BATTERY_POLICY_H

#include <linux/types.h>

#define TBJ606F_EMPTY_MV	2950
#define TBJ606F_EMPTY_COLD_MV	2850
#define TBJ606F_CUTOFF_MV	3050
#define TBJ606F_LOW_MV		3200

/* The OEM mm8013 driver reports mV; the PMIC QG reports uV. */
static inline bool tbj606f_above_voltage(int fg_mv, int pmic_uv, int limit_mv)
{
	return fg_mv > limit_mv && fg_mv <= 4400 &&
	       pmic_uv > limit_mv * 1000 && pmic_uv <= 4400000;
}

static inline bool tbj606f_ignore_empty_irq(int soc, int fg_mv, int pmic_uv)
{
	return soc > 2 && soc <= 100 &&
	       tbj606f_above_voltage(fg_mv, pmic_uv, 3000);
}

static inline bool tbj606f_limit_soc_step(int previous, int sample, int fg_mv,
					 int pmic_uv)
{
	return previous >= 0 && previous <= 100 && sample >= 0 &&
	       sample <= 100 && previous - sample > 2 &&
	       tbj606f_above_voltage(fg_mv, pmic_uv, TBJ606F_CUTOFF_MV);
}

#endif

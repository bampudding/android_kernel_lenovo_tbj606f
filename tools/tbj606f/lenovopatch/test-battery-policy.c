/* SPDX-License-Identifier: GPL-2.0-only */
#include <assert.h>
#include "tbj606f-battery-policy.h"

int main(void)
{
	assert(TBJ606F_EMPTY_MV == 2950);
	assert(TBJ606F_EMPTY_COLD_MV == 2850);
	assert(TBJ606F_CUTOFF_MV == 3050);
	assert(TBJ606F_LOW_MV == 3200);

	assert(tbj606f_ignore_empty_irq(12, 3400, 3400000));
	assert(!tbj606f_ignore_empty_irq(2, 3400, 3400000));
	assert(!tbj606f_ignore_empty_irq(0, 3400, 3400000));
	assert(!tbj606f_ignore_empty_irq(104, 3400, 3400000));
	assert(!tbj606f_ignore_empty_irq(12, 3000, 3400000));
	assert(!tbj606f_ignore_empty_irq(12, 3400, 3000000));
	assert(!tbj606f_ignore_empty_irq(12, -1, 3400000));
	assert(!tbj606f_ignore_empty_irq(12, 3400, -1));
	assert(!tbj606f_ignore_empty_irq(12, 3400, 3400));
	assert(!tbj606f_ignore_empty_irq(12, 5000, 3400000));

	assert(tbj606f_limit_soc_step(12, 0, 3200, 3200000));
	assert(tbj606f_limit_soc_step(12, 9, 3200, 3200000));
	assert(!tbj606f_limit_soc_step(12, 10, 3200, 3200000));
	assert(!tbj606f_limit_soc_step(4, 0, 3050, 3200000));
	assert(!tbj606f_limit_soc_step(4, 0, 3200, 3050000));
	assert(!tbj606f_limit_soc_step(4, 0, -1, 3200000));
	assert(!tbj606f_limit_soc_step(4, 0, 3200, -1));
	assert(!tbj606f_limit_soc_step(-1, 0, 3200, 3200000));
	assert(!tbj606f_limit_soc_step(22, 23, 3200, 3200000));
	return 0;
}

#ifndef CORE_MASK
#define CORE_MASK RKNN_NPU_CORE_2
#endif
#include "../bridge.c"
int visual_start(void){
 if(start("../visual.rknn"))return -1;
 return rknn_set_core_mask(ctx,CORE_MASK);
}

#include <stdio.h>
#include "rknn_api.h"
static rknn_context ctx;
static rknn_tensor_attr in, out;
#define TRY(x) do {int rc=(x);if(rc<0){fprintf(stderr,"%s failed %d\n",#x,rc);return rc;}}while(0)
int start(char *path){
 TRY(rknn_init(&ctx,path,0,0,NULL));
 rknn_input_output_num n;
 TRY(rknn_query(ctx,RKNN_QUERY_IN_OUT_NUM,&n,sizeof n));
 printf("%s inputs=%u outputs=%u\n",path,n.n_input,n.n_output);
 for(int i=0;i<n.n_input;i++){
 in.index=i;
 TRY(rknn_query(ctx,RKNN_QUERY_INPUT_ATTR,&in,sizeof in));
 printf("%s type=%d fmt=%d %d %d %d %d\n",in.name,in.type,in.fmt,in.dims[0],in.dims[1],in.dims[2],in.dims[3]);
 }
 TRY(rknn_query(ctx,RKNN_QUERY_OUTPUT_ATTR,&out,sizeof out));
 printf("output %s elements=%d\n",out.name,out.n_elems);
 return 0;
}
void stop(void){rknn_destroy(ctx);}
int infer(void *data,int bytes,float *result){
 if(in.index || bytes!=in.n_elems*4 || out.n_elems!=512)return -1;
 rknn_input x={.buf=data,.size=bytes,.fmt=in.fmt,.type=in.type==RKNN_TENSOR_INT32?RKNN_TENSOR_INT32:RKNN_TENSOR_FLOAT32};
 TRY(rknn_inputs_set(ctx,1,&x));
 TRY(rknn_run(ctx,NULL));
 rknn_output y={.want_float=1,.is_prealloc=1,.buf=result,.size=512*sizeof(float)};
 TRY(rknn_outputs_get(ctx,1,&y,NULL));
 TRY(rknn_outputs_release(ctx,1,&y));
 return 0;
}

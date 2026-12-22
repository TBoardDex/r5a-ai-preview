#ifndef CORE_MASK
#define CORE_MASK RKNN_NPU_CORE_0_1
#endif
#include "rknn_api.h"
#include <math.h>
#include <string.h>
#include <stdint.h>
static rknn_context ctx;
static rknn_tensor_attr a[9];
static unsigned char im[640*640*3];
#define CHECK(x) if((x)<0)return -1
int init_det(void){
 CHECK(rknn_init(&ctx,"person.rknn",0,0,NULL));
 CHECK(rknn_set_core_mask(ctx,CORE_MASK));
 for(int i=0;i<9;i++){
  a[i].index=i;
  CHECK(rknn_query(ctx,RKNN_QUERY_OUTPUT_ATTR,a+i,sizeof *a));
  if(a[i].type!=RKNN_TENSOR_INT8 || a[i].fmt!=RKNN_TENSOR_NCHW ||
     a[i].dims[1]!=(int[]){64,80,1}[i%3] || a[i].dims[2]!=(80>>(i/3)) ||
     a[i].dims[3]!=a[i].dims[2])return -1;
 }
 return 0;
}
void end_det(void){rknn_destroy(ctx);}
int detect(unsigned char *p,int w,int h,int stride,float *boxes){
 float s=640.f/(w>h?w:h);
 int W=lroundf(w*s),H=lroundf(h*s),X=(640-W)/2,Y=(640-H)/2;
 memset(im,114,sizeof im);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)
  memcpy(im+3*((y+Y)*640+x+X),p+(y*h/H)*stride+3*(x*w/W),3);
 rknn_input in={.buf=im,.size=sizeof im,.fmt=RKNN_TENSOR_NHWC,.type=RKNN_TENSOR_UINT8};
 CHECK(rknn_inputs_set(ctx,1,&in));
 CHECK(rknn_run(ctx,NULL));
 rknn_output o[9]={0};
 for(int i=0;i<9;i++)o[i].index=i;
 CHECK(rknn_outputs_get(ctx,9,o,NULL));
 int n=0;
 for(int i=0;i<9;i+=3){
  int g=a[i].dims[2],sz=g*g;
  int8_t *cls=o[i+1].buf,*d=o[i].buf;
  for(int j=0;j<sz&&n<1024;j++){
   float score=(cls[j]-a[i+1].zp)*a[i+1].scale;
   if(score<.25f)continue;
   for(int k=0;k<4;k++){
    float sum=0,num=0;
    for(int b=0;b<16;b++){
     float weight=expf(d[(k*16+b)*sz+j]*a[i].scale);
     sum+=weight;num+=weight*b;
    }
    float center=(k%2?j/g:j%g)+.5f;
    boxes[n*5+k]=((center+(k<2?-1:1)*num/sum)*(640/g)-(k%2?Y:X))/s;
   }
   boxes[n++*5+4]=score;
  }
 }
 CHECK(rknn_outputs_release(ctx,9,o));
 return n;
}
void crop(unsigned char *p,int stride,int x,int y,int w,int h,float *out,unsigned char *patch){
 float mean[]={.48145466,.4578275,.40821073},std[]={.26862954,.26130258,.27577711};
 for(int j=0;j<224;j++)for(int i=0;i<224;i++){
  unsigned char *rgb=p+(y+j*h/224)*stride+3*(x+i*w/224);
  for(int k=0;k<3;k++)*out++=(rgb[k]/255.f-mean[k])/std[k];
  if(i>=74&&i<86&&j>=132&&j<144){memcpy(patch,rgb,3);patch+=3;}
 }
}

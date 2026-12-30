#define _GNU_SOURCE
#include <assert.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <linux/perf_event.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include <zlib.h>
#include ".bench/api.h"

typedef uint64_t U;
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"%s line %d: %s\n",#x,__LINE__,strerror(errno)); exit(2); } } while(0)
#define SYM(k) static __typeof__(&bench_##k) k
SYM(mix); SYM(lanes); SYM(real); SYM(divide);
static __typeof__(&bench_select) select_fn; SYM(sum); SYM(chase);
SYM(naive); SYM(matrix); SYM(tiled); SYM(triad); SYM(sort); SYM(sieve); SYM(ints);
SYM(bytes); SYM(fp); SYM(transfer); SYM(pump);
static int (*trapcode)(void), (*enter)(void);
static void (*leave)(void);
static U ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC_RAW,&t);
    return (U)t.tv_sec*1000000000+t.tv_nsec;
}

// glibc dynamic symbol interposition. Only the invoking thread is counted.
static _Thread_local volatile int tracking;
static _Thread_local U allocs, requested;
extern void *__libc_malloc(size_t), *__libc_calloc(size_t,size_t), *__libc_realloc(void*,size_t);
extern void *__libc_memalign(size_t,size_t);
static void count(size_t n){if(tracking){allocs++; requested+=n;}}
void *malloc(size_t n){count(n); return __libc_malloc(n);}
void *calloc(size_t n,size_t m){count(n*m); return __libc_calloc(n,m);}
void *realloc(void *p,size_t n){count(n); return __libc_realloc(p,n);}
void *aligned_alloc(size_t a,size_t n){count(n);return __libc_memalign(a,n);}
int posix_memalign(void **p,size_t a,size_t n){
    if(a<sizeof(void*) || (a&(a-1))) return EINVAL;
    count(n);void *v=__libc_memalign(a,n);
    if(!v)return ENOMEM;
    *p=v;return 0;
}

static int perf[3]={-1,-1,-1};
static void counters(void){
    int events[]={PERF_COUNT_HW_CPU_CYCLES, PERF_COUNT_HW_INSTRUCTIONS, PERF_COUNT_HW_CACHE_MISSES};
    for(int i=0;i<3;i++){
        struct perf_event_attr a={.size=sizeof(a),.type=PERF_TYPE_HARDWARE,.config=events[i],
            .disabled=1,.exclude_kernel=1,.exclude_hv=1,
            .read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
        perf[i]=syscall(SYS_perf_event_open,&a,0,-1,-1,0);
    }
}

static int cpus[8], width, jobs, sock=-1, basefd;
static U n, op, seed=829347, answers[8];
static char *key;
static pthread_barrier_t start, done;
static void pin(int cpu){
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu,&set);
    CHECK(!sched_setaffinity(0,sizeof(set),&set));
}
static void *worker(void *p){
    int i=(int)(intptr_t)p;
    pin(cpus[i]);
    if(enter) CHECK(enter()==0);
    for(;;){
        pthread_barrier_wait(&start);
        for(int k=i;k<jobs;k+=width){
            answers[k]=mix(n,seed+k);
            if(trapcode)CHECK(!trapcode());
        }
        pthread_barrier_wait(&done);
    }
    return NULL;
}
static void *peer(void *p){
    int fd=(int)(intptr_t)p;
    pin(cpus[1]);
    char buf[65536];
    ssize_t len;
    while((len=read(fd,buf,sizeof(buf)))>0){
        ssize_t off=0;
        while(off<len){
            ssize_t sent=write(fd,buf+off,len-off);
            CHECK(sent>0);off+=sent;
        }
    }
    return NULL;
}
static void setup_peer(int tcp){
    int other,one=1;
    if(tcp){
        struct sockaddr_in addr={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
        socklen_t size=sizeof(addr);
        int server=socket(AF_INET,SOCK_STREAM,0);
        CHECK(!bind(server,(void*)&addr,size));
        CHECK(!getsockname(server,(void*)&addr,&size));
        CHECK(!listen(server,1));
        sock=socket(AF_INET,SOCK_STREAM,0);
        CHECK(!connect(sock,(void*)&addr,size));
        other=accept(server,NULL,NULL);
        CHECK(other>=0);
        CHECK(!setsockopt(sock,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one)));
        CHECK(!setsockopt(other,IPPROTO_TCP,TCP_NODELAY,&one,sizeof(one)));
        close(server);
    }else{
        int pair[2];CHECK(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
        sock=pair[0];other=pair[1];
    }
    pthread_t thread;
    CHECK(!pthread_create(&thread,NULL,peer,(void*)(intptr_t)other));
}

static U al,bl,cl;
static void *a,*b,*c;
static void *buffer(const char *file,U size){
    void *buf;
    CHECK(!posix_memalign(&buf,64,size+64));
    memset(buf,0,size+64);
    if(file && size){
        FILE *f=fopen(file,"rb"); CHECK(f);
        CHECK(fread(buf,1,size,f)==size);
        fclose(f);
    }
    return buf;
}
#define IS(x) (!strcmp(key,#x))
static U run(void){
    U result=0;
    double value;
    if(IS(mix)) return mix(n,seed);
    if(IS(lanes)) return lanes(n,seed);
    if(IS(divide))return divide(n,seed);
    if(IS(real)){value=real(n,0.75); memcpy(&result,&value,8);return result;}
    if(IS(select))return select_fn(a,al/8,op);
    if(IS(sum))return sum(a,al/8,n);
    if(IS(chase))return chase(a,al/8,n);
    if(IS(ints))return ints(op,a,al/8,c,cl/8);
    if(IS(bytes))return bytes(op,a,al,c,cl);
    if(IS(sort))sort(c,cl/8);
    else if(IS(sieve))return sieve(c,cl);
    else if(IS(naive))naive(n,a,al/8,b,bl/8,c,cl/8);
    else if(IS(matrix))matrix(n,a,al/8,b,bl/8,c,cl/8);
    else if(IS(tiled))tiled(n,a,al/8,b,bl/8,c,cl/8);
    else if(IS(triad))triad(a,al/8,b,bl/8,c,cl/8);
    else if(IS(fp)){
        value=fp(op,a,al/8,b,bl/8,c,cl/8);
        memcpy(&result,&value,8);
    }
    else if(IS(pump))return pump(basefd,n,a,al,c,cl);
    else if(IS(file) || IS(tcp) || IS(unixsock))return transfer(op,sock,n,a,al,c,cl);
    else if(IS(parallel)){
        pthread_barrier_wait(&start);
        pthread_barrier_wait(&done);
    } else CHECK(0);
    return result;
}

int main(int argc,char **argv){
    CHECK(argc==10);
    key=argv[2]; op=strtoull(argv[3],0,10); n=strtoull(argv[4],0,10);
    al=atoll(argv[5]);bl=atoll(argv[6]);cl=atoll(argv[7]);
    char *p=argv[8]; int nc=0;
    for(char *x=strtok(p,",");x && nc<8;x=strtok(NULL,","))cpus[nc++]=atoi(x);
    pin(cpus[0]);
    void *lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
    if(!lib){fprintf(stderr,"%s\n",dlerror());return 2;}
#define LOAD(k) CHECK((k=dlsym(lib,"bench_" #k)))
    LOAD(mix);LOAD(lanes);LOAD(divide);LOAD(real);
    CHECK((select_fn=dlsym(lib,"bench_select")));
    LOAD(sum);LOAD(chase);LOAD(ints);LOAD(bytes);LOAD(sort);LOAD(sieve);
    LOAD(naive);LOAD(matrix);LOAD(tiled);LOAD(triad);LOAD(fp);LOAD(transfer);LOAD(pump);
    trapcode=dlsym(lib,"blood_last_trap_code");enter=dlsym(lib,"blood_thread_enter");
    leave=dlsym(lib,"blood_thread_leave");
    if(strstr(argv[1],"blood.so")) CHECK(trapcode && enter && leave);
    a=buffer("a",al); b=buffer("b",bl); c=buffer(NULL,cl);
    if(IS(parallel)){
        width=op;jobs=atoi(argv[9]);CHECK(jobs<=8 && width<=nc);
        CHECK(!pthread_barrier_init(&start,NULL,width+1));
        CHECK(!pthread_barrier_init(&done,NULL,width+1));
        for(int i=0;i<width;i++){
            pthread_t t;CHECK(!pthread_create(&t,NULL,worker,(void*)(intptr_t)i));
        }
    }else counters();
    FILE *tmp=NULL;
    if(IS(file)){
        tmp=tmpfile();CHECK(tmp); sock=fileno(tmp);
        if(!op) CHECK(write(sock,a,al)==(ssize_t)al);
    }
    if(IS(tcp)||IS(unixsock))setup_peer(IS(tcp));
    if(IS(pump)){
        for(U i=0;i<n;i++){
            int f[2];CHECK(!socketpair(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK,0,f));
            if(!i)basefd=f[0];
            CHECK(f[0]==basefd+(int)i*2 && f[1]==f[0]+1);
        }
    }
    puts("ready");fflush(stdout);
    while(getchar()=='r'){
        alarm(30);
        if(IS(sort))memcpy(c,a,cl);else memset(c,0,cl);
        if(IS(file)){
            if(op)CHECK(!ftruncate(sock,0));
            CHECK(lseek(sock,0,SEEK_SET)==0);
        }
        for(int i=0;i<3;i++)if(perf[i]>=0){
            CHECK(!ioctl(perf[i],PERF_EVENT_IOC_RESET,0));
            CHECK(!ioctl(perf[i],PERF_EVENT_IOC_ENABLE,0));
        }
        allocs=requested=0;
        tracking=1;
        U before=ns(), result=run(), elapsed=ns()-before;
        tracking=0;
        long long measured[3]={-1,-1,-1};
        for(int i=0;i<3;i++)if(perf[i]>=0){
            CHECK(!ioctl(perf[i],PERF_EVENT_IOC_DISABLE,0));
            U v[3];
            if(read(perf[i],v,sizeof(v))==sizeof(v) && v[1] && v[1]==v[2])
                measured[i]=v[0];
        }
        if(trapcode)CHECK(!trapcode());
        if(IS(file) && op)CHECK(pread(sock,c,cl,0)==(ssize_t)cl);
        if(IS(parallel))memcpy(c,answers,cl);
        U crc=crc32(0,c,cl);
        // getrusage can carry the parent's pre-exec high-water mark on Linux.
        long peak=0; char line[256];
        FILE *status=fopen("/proc/self/status","r");CHECK(status);
        while(fgets(line,sizeof(line),status))
            if(sscanf(line,"VmHWM: %ld",&peak)==1)break;
        fclose(status); CHECK(peak>0);
        alarm(0);
        printf("%lu %lu %lu %ld %lu %lu %lld %lld %lld\n",elapsed,result,crc,peak,
            allocs,requested,measured[0],measured[1],measured[2]);
        fflush(stdout);
    }
    return 0;
}

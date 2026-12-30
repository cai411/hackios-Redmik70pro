/* Microseconds on the uptime clock. Never defer an earlier CA deadline,
 * replace an idle sentinel, or keep the renderer awake after input ends. */
#include <stdint.h>
static inline double c60_target(double grid,uint64_t now,uint64_t input){
    if(!input || input>now || now-input>15000)return grid;
    double t=(double)now*1e-6;
    if(!(grid>t+0.004 && grid<t+0.150))return grid;
    double advance=grid-0.003;
    double bound=t+0.0135;
    return advance<bound?advance:bound;
}
static inline int c60_due(uint64_t now,uint64_t last,uint64_t event,unsigned slow){
    return slow<2 && event && now>=event && now-event<=16667 &&
           (!last || (now>=last && now-last>=16667));
}

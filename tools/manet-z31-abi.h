struct ca31_view { unsigned sid,serial,writers,w,h,pitch,x,y; };
struct ca31_req { uint64_t ptr[3]; unsigned n,pad; struct ca31_view view[3]; };

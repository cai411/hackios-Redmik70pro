"""Process pending Control Center properties once while its loaded root is hidden."""


def attach(parts):
    name = 'manet-z87-cc.inc'
    src = parts[name]
    if b'c105c_properties(' in src:
        raise ValueError('Control Center property hook already present')

    def before(anchor, code):
        nonlocal src
        key = anchor.encode()
        if src.count(key) != 1:
            raise ValueError((name, anchor))
        src = src.replace(key, code.encode() + key)

    before('static void c80_prepare(id root,id page){', r'''static unsigned c105c_tried,c105c_done,c105c_us;
static void c105c_properties(id root,id page,uint64_t until){
    if(!pthread_main_np() || c105c_tried || !root || !page ||
       c79_status!=8 || c79_was!=3 || c79_views!=3 ||
       !c86_idle(c60_closed,z23_clock.active,c79_ups,z23_now(),until))return;
    /* Header preparation can call back into UIKit. Recheck the same hidden
     * controller and page, without loading a view or retaining UI objects. */
    id coord=c79_get((id)objc_getClass("SBControlCenterCoordinator"),"sharedInstanceIfExists");
    id ctrl=c79_get(coord,"embeddedDisplayControlCenterController");
    if(!ctrl)ctrl=c79_get(coord,"_mostPresentableControlCenterController");
    if(!ctrl || c79_get(ctrl,"viewController")!=root ||
       c79_get(root,"pagingViewController")!=page)return;
    id view=c79_get(page,"viewIfLoaded");
    if(!view || c79_bool(c79_get(root,"viewIfLoaded"),"isHidden")!=1 ||
       c79_bool(ctrl,"isVisible")!=0 || c79_bool(ctrl,"isPresentedOrDismissing")!=0)return;
    uint64_t start=z23_now();
    if(c105c_tried || !c86_idle(c60_closed,z23_clock.active,c79_ups,start,until))return;
    c105c_tried=1;
    c105c_done=c79_call(view,"updatePropertiesIfNeeded");
    c105c_us=(unsigned)(z23_now()-start);
}
''')
    before('    c80_walk(page,7,t+50000);', '    c105c_properties(root,page,t+50000);\n')
    before('    c86_report();', r'''    say("manet-z105c: tried=%u done=%u us=%u\n",c105c_tried,c105c_done,c105c_us);
''')
    parts[name] = src
    return parts

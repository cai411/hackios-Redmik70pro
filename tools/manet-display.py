"""Restore the real SpringBoard backlight and display-link paths in a test build."""
from pathlib import Path
import hashlib
import runpy
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp"
BASE = TMP / "libsrc/inject26.var49x-displaylink-bypass.c"
RETRY = "--retry" in sys.argv[1:]
HID = "--hid" in sys.argv[1:]
HID_DIRECT = "--hid-direct" in sys.argv[1:]
DISPLAY_N = "--display-n" in sys.argv[1:]
Y1_NEXT = "--y1a" in sys.argv[1:]
Z1 = "--z1" in sys.argv[1:]
Z8 = "--z8" in sys.argv[1:]
Z7 = Z8 or "--z7" in sys.argv[1:]
Z6 = Z7 or "--z6" in sys.argv[1:]
Z3 = Z6 or "--z3" in sys.argv[1:]
Z2B = Z3 or "--z2b" in sys.argv[1:]
Z2A = Z2B or "--z2a" in sys.argv[1:]
Z2 = Z2A or "--z2" in sys.argv[1:]
Z = Z2 or Z1 or "--z" in sys.argv[1:]
Y1_B = Z or "--y1b" in sys.argv[1:]
Y1 = "--y1" in sys.argv[1:] or Y1_NEXT or Y1_B
DISPLAY_L = DISPLAY_N or "--display-l" in sys.argv[1:] or Y1
HID_EARLY_J = DISPLAY_L or "--hid-early-j" in sys.argv[1:]
HID_OBSERVE_I = HID_EARLY_J or "--hid-observe-i" in sys.argv[1:]
HID_TIMING_H = HID_OBSERVE_I or "--hid-timing-h" in sys.argv[1:]
HID_PRIORITY_G = HID_TIMING_H or "--hid-priority-g" in sys.argv[1:]
HID_PROBE_G = HID_PRIORITY_G or "--hid-probe-g" in sys.argv[1:]
HID_SINGLE = HID_PROBE_G or "--hid-single" in sys.argv[1:]
HID_CLASSIFY = HID_SINGLE or "--hid-classify" in sys.argv[1:]
HID_ACK = HID_CLASSIFY or "--hid-ack" in sys.argv[1:]
HID_DISCOVER = HID_ACK or "--hid-discover" in sys.argv[1:]
HID_CONNECTED = "--hid-connected" in sys.argv[1:] or HID_DISCOVER
HID_DELAY = "--hid-delay" in sys.argv[1:] or HID_CONNECTED
HID_GATE = "--hid-gate" in sys.argv[1:] or HID_DELAY
HID_BATCH = "--hid-batch" in sys.argv[1:] or HID_GATE
HID_READER = "--hid-reader" in sys.argv[1:] or HID_BATCH
HID_RECOVER = "--hid-recover" in sys.argv[1:] or HID_READER
HID_SETTLE = "--hid-settle" in sys.argv[1:] or HID_RECOVER
EARLY_DIRECT = "--early-direct" in sys.argv[1:] or HID_SETTLE
LATE_READY = "--late-ready" in sys.argv[1:] or EARLY_DIRECT
SCENE_READY = "--scene-ready" in sys.argv[1:] or LATE_READY
HID_WAIT = "--hid-wait" in sys.argv[1:] or HID_DIRECT or SCENE_READY
CONNECT = "--connect" in sys.argv[1:] or HID
SCENE = "--scene" in sys.argv[1:] or CONNECT
READY = "--ready" in sys.argv[1:] or SCENE
CONNECT = CONNECT or HID_WAIT
SCENE = SCENE or HID_WAIT
READY = READY or HID_WAIT
VARIANT = "var51f" if HID_DIRECT else ("var51e" if HID_WAIT else ("var51d" if HID else ("var51c" if CONNECT else ("var51b" if SCENE else ("var51a" if READY else ("var50a" if RETRY else "var49z"))))))
if SCENE_READY:
    VARIANT = "var51h" if LATE_READY else "var51g"
if EARLY_DIRECT:
    VARIANT = "var51j" if HID_SETTLE else "var51i"
if HID_RECOVER:
    VARIANT = "var53c36a" if HID_READER else "var53c36"
if HID_BATCH:
    VARIANT = "var53c37a" if HID_GATE else "var53c37"
if HID_DELAY:
    VARIANT = "var53c37b"
if HID_CONNECTED:
    VARIANT = "var53c37c"
if HID_DISCOVER:
    VARIANT = "var53c37d"
if HID_ACK:
    VARIANT = "var53c37e"
if HID_CLASSIFY:
    VARIANT = "var53c37f"
if HID_SINGLE:
    VARIANT = "var53c37f1"
if HID_PROBE_G:
    VARIANT = "var53c37g"
if HID_PRIORITY_G:
    VARIANT = "var53c37g1"
if HID_TIMING_H:
    VARIANT = "var53c37h"
if HID_OBSERVE_I:
    VARIANT = "var53c37i"
if HID_EARLY_J:
    VARIANT = "var53c37j1"
if DISPLAY_L:
    VARIANT = "var53c37n3" if DISPLAY_N else "var53c37l"
if Y1:
    VARIANT = "var53c37y1" if Y1_NEXT else ("var53c37y2" if Y1_B else "var53c37y")
if Z8: VARIANT = "var53c37z8"
elif Z7: VARIANT = "var53c37z7"
elif Z6: VARIANT = "var53c37z6"
elif Z3: VARIANT = "var53c37z3"
elif Z: VARIANT = "var53c37z2b" if Z2B else "var53c37z2a" if Z2A else "var53c37z2" if Z2 else "var53c37z1" if Z1 else "var53c37z"
SOURCE = TMP / f"libsrc/inject26.{VARIANT}-{'ready' if READY else 'native'}.c"
OUTPUT = TMP / f"libhakios26.{VARIANT}-native.dylib"

TRACE = r"""
/* Keep the system's response, including a missing state controller. */
static id (*manet_original_state_control)(id, SEL);
static void (*manet_native_prepare)(id, SEL);

static id
manet_observe_control(id display, SEL sel)
{
    id control = manet_original_state_control(display, sel);
    say("hakios26: manet display %p stateControl=%s\n", (void *)display,
        control ? object_getClassName(control) : "nil");
    return control;
}

static void
manet_observe_prepare(id self, SEL sel)
{
    say("hakios26: manet display prepare begin\n");
    manet_native_prepare(self, sel);
    say("hakios26: manet display prepare complete\n");
}
"""


EXIT_TRACE = r"""
#include <execinfo.h>
#include <stdlib.h>
#include <unistd.h>
static void
manet_exit_trace(void)
{
    void *frames[20];
    int count = backtrace(frames, 20);
    for (int i = 0; i < count; i++)
        say("hakios26: manet exit pid=%d frame=%d pc=%p\n", getpid(), i, frames[i]);
}
"""

RETRY_CONTROL = r"""
    /* The first lookup may precede publication of the display. Avoid a
     * permanent stall and never substitute a made-up controller. */
    for (unsigned i = 0; control == nil && i < 4; ++i) {
        say("hakios26: manet display pid=%d retry=%u\n", getpid(), i+1);
        usleep(10000u << i);
        control = manet_original_state_control(display, sel);
    }
"""


READY_TRACE = r"""
/* SpringBoard owns this start-up sequence on its main queue. Give pending
 * display notifications a chance to run while the server becomes available. */
static int manet_pending;
static void
manet_prepare_when_ready(id self, SEL sel, unsigned attempt)
{
    Class cls = objc_getClass("CADisplay");
    SEL main = sel_registerName("mainDisplay");
    id display = cls && class_respondsToSelector(object_getClass((id)cls), main)
        ? ((id (*)(Class, SEL))objc_msgSend)(cls, main) : nil;
    id control = display && manet_original_state_control
        ? manet_original_state_control(display, sel_registerName("stateControl")) : nil;
    if (cls && manet_original_state_control && !control && attempt < 50) {
        if (!attempt) say("hakios26: manet display waiting pid=%d\n", getpid());
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC),
            dispatch_get_main_queue(), ^{ manet_prepare_when_ready(self, sel, attempt+1); });
        return;
    }
    say("hakios26: manet display pid=%d attempts=%u ready=%d\n", getpid(), attempt, control != nil);
    manet_native_prepare(self, sel);
    manet_pending = 0;
    say("hakios26: manet display prepare complete\n");
}
static void
manet_observe_prepare(id self, SEL sel)
{
    if (!manet_pending) {
        manet_pending = 1;
        manet_prepare_when_ready(self, sel, 0);
    }
}
"""


def scene_trace(trace):
    # Timestamp the existing lookups, including retries. Never query the display
    # a second time just to log it. The two selectors can run on different threads.
    trace = trace.replace("static int manet_pending;", "")
    helper = """static _Atomic int manet_pending;
static void manet_scene(const char *stage, unsigned attempt, int ready)
{
    say("hakios26: manet-scene: pid=%d step=%s n=%u ready=%d pending=%d at=%llu\\n",
        getpid(), stage, attempt, ready, manet_pending,
        (unsigned long long)mach_absolute_time());
}
"""
    trace = trace.replace("#include <unistd.h>\n", "#include <unistd.h>\n" + helper, 1)
    for marker, event in (
        ('    say("hakios26: manet display %p', 'manet_scene("lookup", 0, control != nil);'),
        ("    if (cls && manet_original_state_control", 'manet_scene("probe", attempt, control != nil);'),
        ("    manet_native_prepare(self, sel);", 'manet_scene("begin", attempt, control != nil);'),
        ("    manet_pending = 0;", 'manet_scene("end", attempt, control != nil);'),
    ):
        if trace.count(marker) != 1:
            raise ValueError(marker)
        trace = trace.replace(marker, "    " + event + "\n" + marker)
    return trace


CONNECT_TRACE = r"""
/* Match the observed two-object method signatures before installing observers. */
static void (*manet_configure_scene)(id, SEL, id, id);
static id (*manet_init_display_link)(id, SEL, id, id);
static unsigned manet_scene_calls, manet_link_calls;

static void
manet_scene_event(const char *step, bool first, bool second)
{
    say("hakios26: manet-connect: pid=%d step=%s first=%d second=%d pending=%d at=%llu\n",
        getpid(), step, first, second, manet_pending,
        (unsigned long long)mach_absolute_time());
}

static void
manet_observe_scene(id self, SEL sel, id scene, id context)
{
    if (__atomic_fetch_add(&manet_scene_calls, 1, __ATOMIC_RELAXED) < 6) {
        manet_scene_event("scene-enter", scene != nil, context != nil);
    }
    manet_configure_scene(self, sel, scene, context);
}

static id
manet_observe_display_link(id self, SEL sel, id display, id backlight)
{
    if (__atomic_fetch_add(&manet_link_calls, 1, __ATOMIC_RELAXED) < 6) {
        manet_scene_event("display-link", display != nil, backlight != nil);
    }
    return manet_init_display_link(self, sel, display, backlight);
}

static bool
manet_install_observer(const char *name, const char *selector, const char *encoding,
    IMP replacement, IMP *original)
{
    Class cls = objc_getClass(name);
    Method method = cls ? class_getInstanceMethod(cls, sel_registerName(selector)) : NULL;
    const char *actual = method ? method_getTypeEncoding(method) : NULL;
    return actual && strcmp(actual, encoding) == 0 &&
        swizzle(name, selector, replacement, original);
}

static void
manet_install_connect_trace(void)
{
    bool has_scene = manet_install_observer("SBManagedDisplayWindowSceneDelegate",
        "_configureForConnectingWindowScene:windowSceneContext:", "v32@0:8@16@24",
        (IMP)manet_observe_scene, (IMP *)&manet_configure_scene);
    bool has_link = manet_install_observer("SBDisplayLinkController",
        "initWithCADisplay:backlight:", "@32@0:8@16@24",
        (IMP)manet_observe_display_link, (IMP *)&manet_init_display_link);
    manet_scene_event("installed", has_scene, has_link);
}
"""


def trace_hid(src):
    # Keep the same event client, properties, callback context and open check.
    marker = "service = IOHIDVirtualServiceClientCreateWithCallbacks(client, properties, &service_callbacks, NULL, made);"
    old = marker + "\n\t\tif (service == NULL) {\n\t\t\tbreak;"
    new = marker + r'''
		if (display) {
			say("hakios26: input: create n=%d ok=%d at=%llu\n", attempt, service != NULL,
			    (unsigned long long)mach_absolute_time());
		}
		if (service == NULL) {
			if (display && attempt < 7) {
				sleep(2);
				continue;
			}
			break;'''
    if src.count(old) != 1:
        raise ValueError("Unexpected HID registration loop")
    src = src.replace(old, new)
    old = 'if (made->opened) {\n\t\t\tbreak;'
    if src.count(old) != 1:
        raise ValueError("Unexpected HID open check")
    return src.replace(old, r'''if (made->opened) {
			if (display) {
				say("hakios26: input: opened n=%d at=%llu\n", attempt,
				    (unsigned long long)mach_absolute_time());
			}
            break;''')


def trace_hid_wait(src):
    # The old loop reused one event-system client even when the underlying
    # virtual-service connection had gone away.  Start clean on each retry.
    old = '''	sleep(3);                       /* let backboardd get as far as starting its event server */
	for (unsigned i = 0; screen == NULL && i < sizeof(types) / sizeof(types[0]); i++) {
		/* this waits until the server (this very program) answers */
		client = IOHIDEventSystemClientCreateWithType(NULL, types[i], NULL);
		if (client == NULL) {
			say("hakios: input: no HID client of type %d\\n", types[i]);
			continue;
		}
		IOHIDEventSystemClientScheduleWithDispatchQueue(client, dispatch_queue_create("hakios.input", NULL));
		screen = make_service(client, "HakiOS touch screen", HID_PAGE_DIGITIZER, HID_USAGE_TOUCH_SCREEN, true);
		if (screen == NULL) {
			say("hakios: input: a HID client of type %d may not create services\\n", types[i]);
		}
	}'''
    new = '''	sleep(3);                       /* let backboardd start its event server */
	dispatch_queue_t queue = dispatch_queue_create("hakios.input", NULL);
	for (unsigned round = 0; screen == NULL && round < 90; round++) {
		int type = types[round % 2];
		client = IOHIDEventSystemClientCreateWithType(NULL, type, NULL);
		if (client == NULL) {
			say("hakios26: input: client null round=%u type=%d\\n", round, type);
			sleep(1);
			continue;
		}
		IOHIDEventSystemClientScheduleWithDispatchQueue(client, queue);
		usleep(250000);
		screen = make_service(client, "HakiOS touch screen", HID_PAGE_DIGITIZER, HID_USAGE_TOUCH_SCREEN, true);
		if (screen == NULL) {
			say("hakios26: input: fresh client round=%u type=%d service=null\\n", round, type);
			CFRelease(client);
			client = NULL;
			sleep(1);
		}
	}'''
    if src.count(old) != 1:
        raise ValueError("Unexpected HID client loop")
    src = src.replace(old, new)
    # A fresh client gets one creation attempt.  A non-NULL service still
    # uses the original open-wait/retry loop below.
    old = '''		if (service == NULL) {
			break;
		}'''
    if src.count(old) != 1:
        raise ValueError("Unexpected HID create break")
    return src.replace(old, '''		if (service == NULL) {
			if (display) {
				say("hakios26: input: create-null at=%llu\\n",
				    (unsigned long long)mach_absolute_time());
			}
			break;
		}''')


def trace_hid_direct(src):
    # A type-4 simple client can dispatch a fully-formed digitizer event even
    # when the local event server refuses to publish a virtual service.
    old = 'extern Boolean IOHIDVirtualServiceClientDispatchEvent(IOHIDServiceClientRef service, IOHIDEventRef event);'
    if src.count(old) != 1:
        raise ValueError("Unexpected HID dispatch declaration")
    src = src.replace(old, old +
        '\nextern int IOHIDEventSystemClientDispatchEvent(IOHIDEventSystemClientRef client, IOHIDEventRef event);')
    old = '/* One frame of the touch screen: the hand, and under it every finger that is down or has just lifted. */'
    if src.count(old) != 1:
        raise ValueError("Unexpected touch frame comment")
    src = src.replace(old, '''/* Fallback when the virtual service could not be created: the same event
 * through a simple client's direct dispatch channel. */
static IOHIDEventSystemClientRef direct_event_client;
static unsigned direct_event_posts;

''' + old)
    old = '\tIOHIDVirtualServiceClientDispatchEvent(screen, hand);\n\tCFRelease(hand);'
    if src.count(old) != 1:
        raise ValueError("Unexpected touch frame dispatch")
    src = src.replace(old, '''\tif (screen != NULL) {
\t\tIOHIDVirtualServiceClientDispatchEvent(screen, hand);
\t} else if (direct_event_client != NULL) {
\t\tint posted = IOHIDEventSystemClientDispatchEvent(direct_event_client, hand);
\t\tunsigned n = __atomic_fetch_add(&direct_event_posts, 1, __ATOMIC_RELAXED);
\t\tif (n < 24 || t->type != HAKIOS_TOUCH_MOVE) {
\t\t\tsay("hakios26: input: direct post n=%u type=%u rc=%d\\n", n, t->type, posted);
\t\t}
\t}
\tCFRelease(hand);''')
    old = '\tif (screen != NULL) {\n\t\tbuttons = make_service(client, "HakiOS buttons", HID_PAGE_CONSUMER, HID_USAGE_CONSUMER_CONTROL, false);'
    if src.count(old) != 1:
        raise ValueError("Unexpected HID button creation")
    src = src.replace(old, '''\tif (screen == NULL) {
\t\tdirect_event_client = IOHIDEventSystemClientCreateWithType(NULL, HID_CLIENT_SIMPLE, NULL);
\t\tif (direct_event_client != NULL) {
\t\t\tIOHIDEventSystemClientScheduleWithDispatchQueue(direct_event_client, queue);
\t\t\tusleep(250000);
\t\t}
\t\tclient = direct_event_client;
\t\tsay("hakios26: input: virtual unavailable; direct client %p\\n", (void *)direct_event_client);
\t}
\tif (screen != NULL) {
\t\tbuttons = make_service(client, "HakiOS buttons", HID_PAGE_CONSUMER, HID_USAGE_CONSUMER_CONTROL, false);''')
    old = '''\tdispatch_semaphore_signal(input_services_made); /* see wait_for_als_arrival() */
\tif (screen == NULL) {
\t\treturn NULL;
\t}
\tscript_start(screen, buttons);'''
    if src.count(old) != 1:
        raise ValueError("Unexpected HID input startup")
    return src.replace(old, '''\tdispatch_semaphore_signal(input_services_made); /* see wait_for_als_arrival() */
\tif (screen == NULL && direct_event_client == NULL) {
\t\treturn NULL;
\t}
\tif (screen != NULL) {
\t\tscript_start(screen, buttons);
\t}''')


def early_direct(src):
    # Keep the var51h scene path. Limit registration rounds, not open callbacks.
    src = trace_hid_direct(src)
    for old, new in [
        ("round < 150;", "round < 8;"),
        ("IOHIDVirtualServiceClientDispatchEvent(screen, hand);", r'''Boolean ok = IOHIDVirtualServiceClientDispatchEvent(screen, hand);
		if (!ok || t->type != HAKIOS_TOUCH_MOVE) {
			say("hakios26: input: virtual post type=%u ok=%d event=%llu\n",
			    t->type, (int)ok, (unsigned long long)t->time);
		}'''),
        (r'direct post n=%u type=%u rc=%d\n", n, t->type, posted);',
         r'direct post n=%u type=%u rc=%d event=%llu\n", n, t->type, posted, (unsigned long long)t->time);'),
        ("for (;;) {\n\t\tssize_t got = read(device, &t, sizeof(t));", r'''say("hakios26: input: reader start virtual=%d at=%llu\n", screen != NULL,
	    (unsigned long long)mach_absolute_time());
	for (;;) {
		ssize_t got = read(device, &t, sizeof(t));'''),
        ("send_touch(screen, &t);\n\t\t\tif (touch_latency)", r'''if (t.type != HAKIOS_TOUCH_MOVE) {
				say("hakios26: input: read type=%u event=%llu at=%llu\n", t.type,
				    (unsigned long long)t.time, (unsigned long long)read_at);
			}
			send_touch(screen, &t);
			if (touch_latency)'''),
    ]:
        if src.count(old) != 1:
            raise ValueError(f"Unexpected HID baseline for {old}")
        src = src.replace(old, new)
    return src


def hid_settle(src):
    def edit(old, new, count=1):
        nonlocal src
        if src.count(old) != count:
            raise ValueError(f"Unexpected var51i source: {old}")
        src = src.replace(old, new)

    edit("usleep(250000);\n\t\tscreen = make_service", """uint64_t scheduled = mach_absolute_time();
		sleep(2);
		uint64_t attempting = mach_absolute_time();
		screen = make_service""")
    edit('HID_USAGE_TOUCH_SCREEN, true);\n\t\tif (screen == NULL)', r'''HID_USAGE_TOUCH_SCREEN, true);
		say("hakios26: input: register round=%u type=%d opened=%d scheduled=%llu attempt=%llu end=%llu\n",
		    round, type, screen != NULL, (unsigned long long)scheduled, (unsigned long long)attempting,
		    (unsigned long long)mach_absolute_time());
		if (screen == NULL)''')
    # Script and synthetic release paths have no device read timestamp.
    edit("send_touch_locked(IOHIDServiceClientRef screen, const struct hakios_touch *t)",
         "send_touch_locked(IOHIDServiceClientRef screen, const struct hakios_touch *t, uint64_t read_at)", 2)
    edit("send_touch_locked(screen, t);", "send_touch_locked(screen, t, 0);")
    edit("send_touch_locked(screen, &t);", "send_touch_locked(screen, &t, 0);")
    edit("send_touch(screen, &t);", """pthread_mutex_lock(&touch_lock);
			send_touch_locked(screen, &t, read_at);
			pthread_mutex_unlock(&touch_lock);""")
    edit("if (screen != NULL) {\n\t\tBoolean ok =", """uint64_t before = mach_absolute_time(), after = 0;
	if (screen != NULL) {
		Boolean ok =""")
    for call in ("IOHIDVirtualServiceClientDispatchEvent(screen, hand);",
                 "IOHIDEventSystemClientDispatchEvent(direct_event_client, hand);"):
        edit(call, call + "\n\t\tafter = mach_absolute_time();")
    edit("CFRelease(hand);", r'''if (read_at && after) {
		static unsigned serial;
		unsigned n = serial++;
		if (n < 128 || t->type != HAKIOS_TOUCH_MOVE || !(n % 16)) {
			say("hakios26: input: timing n=%u type=%u virtual=%d event=%llu read=%llu begin=%llu end=%llu\n",
			    n, t->type, screen != NULL, (unsigned long long)t->time, (unsigned long long)read_at,
			    (unsigned long long)before, (unsigned long long)after);
		}
	}
	CFRelease(hand);''')
    return src


def prepare_at_scene(src):
    # SpringBoard can enter scene configuration before the main queue services
    # the first delayed probe. Recheck the real controller at that boundary.
    edits = [
        ("static void\nmanet_prepare_when_ready(id self, SEL sel, unsigned attempt)\n{",
         """extern id objc_retain(id);
extern void objc_release(id);
static id manet_waiting_app;
static SEL manet_waiting_sel;
static unsigned manet_generation;
static void
manet_prepare_when_ready(id self, SEL sel, unsigned attempt)
{
    if (manet_pending != 1) return;"""),
        ("        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC),\n"
         "            dispatch_get_main_queue(), ^{ manet_prepare_when_ready(self, sel, attempt+1); });",
         """        if (sceneProbe) return;
        unsigned generation = manet_generation;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC),
            dispatch_get_main_queue(), ^{
                if (generation == manet_generation && manet_pending == 1)
                    manet_prepare_when_ready(self, sel, attempt+1);
            });"""),
        ('    manet_scene("begin", attempt, control != nil);',
         '''    manet_pending = 2;
    manet_scene("begin", attempt, control != nil);'''),
        ('    manet_scene("end", attempt, control != nil);',
         '''    manet_scene("end", attempt, control != nil);
    id app = manet_waiting_app;
    manet_waiting_app = nil;
    if (app) objc_release(app);'''),
        ("        manet_pending = 1;\n        manet_prepare_when_ready(self, sel, 0);",
         """        manet_generation++;
        manet_waiting_app = objc_retain(self);
        manet_waiting_sel = sel;
        manet_pending = 1;
        manet_prepare_when_ready(self, sel, 0);"""),
        ("    manet_configure_scene(self, sel, scene, context);",
         '''    if (pthread_main_np() && manet_pending == 1 && manet_waiting_app) {
        manet_prepare_when_ready(manet_waiting_app, manet_waiting_sel, 51);
    }
    manet_configure_scene(self, sel, scene, context);'''),
        ('    if (attempt <= 1 || control || attempt == 50) {',
         '''    bool sceneProbe = attempt == 51;
    if (sceneProbe) manet_scene("scene-probe", attempt, control != nil);
    if (attempt <= 1 || control || attempt == 50) {'''),
        ("!control && attempt < 50", "!control && (attempt < 50 || sceneProbe)"),
    ]
    for before, after in edits:
        if src.count(before) != 1:
            raise ValueError(before)
        src = src.replace(before, after)
    return src


def late_ready(src):
    # Give the main run loop bounded opportunities to deliver display changes.
    # A delayed prepare may complete during a slice, so recheck state each time.
    old = "        manet_prepare_when_ready(manet_waiting_app, manet_waiting_sel, 51);"
    new = """        static bool probing;
        if (!probing) {
            probing = true;
            unsigned generation = manet_generation;
            manet_prepare_when_ready(manet_waiting_app, manet_waiting_sel, 51);
            for (unsigned n = 0; n < 40 && manet_pending == 1 &&
                    generation == manet_generation; ++n) {
                CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.05, false);
                if (manet_pending == 1 && generation == manet_generation)
                    manet_prepare_when_ready(manet_waiting_app, manet_waiting_sel, 51);
            }
            probing = false;
        }"""
    start = src.index("for (unsigned round = 0; screen == NULL && round < 90; round++)")
    end = src.index("if (screen != NULL)", start)
    loop = src[start:end]
    if loop.count("sleep(1);") != 2 or src.count(old) != 1:
        raise ValueError("Unexpected scene or service retry loop")
    # Keep the original early cadence, then continue into the lock-screen window.
    loop = loop.replace("round < 90", "round < 150").replace("sleep(1);", "sleep(round < 20 ? 1 : 2);")
    return (src[:start] + loop + src[end:]).replace(old, new)


def build():
    text = BASE.read_text(encoding="utf8")
    a = text.index("static void\nsb_skip_prepare_backlight(")
    b = text.index("/* var49t:", a)
    c = text.index("/* var49x: once the TCC", b)
    d = text.index("static void\nspringboard_fixes(void)", c)
    e = text.index("\tdisplaylink_controller_bypass();", d)
    f = text.index("\tint activation =", e)
    init = ('\tswizzle("CADisplay", "stateControl", (IMP)manet_observe_control, (IMP *)&manet_original_state_control);\n'
            '\tswizzle("SpringBoard", "_prepareBacklightServices", (IMP)manet_observe_prepare, (IMP *)&manet_native_prepare);\n')
    trace = TRACE
    if READY:
        trace = '#include <unistd.h>\n' + trace[:trace.index("static void\nmanet_observe_prepare")] + READY_TRACE
        if SCENE:
            trace = scene_trace(trace)
        if CONNECT:
            # Sample the first two probes and readiness boundaries.
            trace = trace.replace('    manet_scene("probe", attempt, control != nil);',
                                  '    if (attempt <= 1 || control || attempt == 50) {\n'
                                  '        manet_scene("probe", attempt, control != nil);\n    }')
            trace = "\n".join(line for line in trace.split("\n")
                              if 'say("hakios26: manet display ' not in line and
                              'control ? object_getClassName(control)' not in line)
            trace += CONNECT_TRACE
            init += "\tmanet_install_connect_trace();\n"
    elif RETRY:
        trace = EXIT_TRACE + trace.replace('    say("hakios26: manet display %p',
                                           RETRY_CONTROL + '    say("hakios26: manet display %p')
        init = "\tatexit(manet_exit_trace);\n" + init
    src = text[:a] + trace + text[b:c] + text[d:e] + init + text[f:]
    if HID_WAIT or HID:
        if src != (TMP / "libsrc/inject26.var51c-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected var51c baseline")
        src = trace_hid_wait(src) if HID_WAIT else trace_hid(src)
        if HID_DIRECT:
            src = trace_hid_direct(src)
        if SCENE_READY:
            if src != (TMP / "libsrc/inject26.var51e-ready.c").read_text(encoding="utf8"):
                raise ValueError("Unexpected var51e baseline")
            src = prepare_at_scene(src)
            if LATE_READY:
                if src != (TMP / "libsrc/inject26.var51g-ready.c").read_text(encoding="utf8"):
                    raise ValueError("Unexpected var51g baseline")
                src = late_ready(src)
                if EARLY_DIRECT:
                    if src != (TMP / "libsrc/inject26.var51h-ready.c").read_text(encoding="utf8"):
                        raise ValueError("Unexpected var51h baseline")
                    src = early_direct(src)
                    if HID_SETTLE:
                        if src != (TMP / "libsrc/inject26.var51i-ready.c").read_text(encoding="utf8"):
                            raise ValueError("Unexpected var51i baseline")
                        src = hid_settle(src)
    if HID_RECOVER:
        if src != (TMP / "libsrc/inject26.var51j-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected var51j baseline")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c36_hid.py"))["recover"](src)
    if HID_READER:
        if src != (TMP/"libsrc/inject26.var53c36-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c36 source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c36a_hid.py"))["reader"](src)
    if HID_BATCH:
        if src != (TMP/"libsrc/inject26.var53c36a-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c36a source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37_hid.py"))["batch"](src)
    if HID_GATE:
        if src != (TMP/"libsrc/inject26.var53c37-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37 source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37a_hid.py"))["gate"](src)
    if HID_DELAY:
        if src != (TMP/"libsrc/inject26.var53c37a-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37a source")
        k='sleep(3);\n    say("manet-c30: gate37'
        assert src.count(k)==1
        src=src.replace(k,k.replace('sleep(3)','sleep(18)'))
    if HID_CONNECTED:
        if src != (TMP/"libsrc/inject26.var53c37b-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37b source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37c_hid.py"))["connected"](src)
    if HID_DISCOVER:
        if src != (TMP/"libsrc/inject26.var53c37c-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37c source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37d_hid.py"))["discover"](src)
    if HID_ACK:
        if src != (TMP/"libsrc/inject26.var53c37d-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37d source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37e_hid.py"))["ack"](src)
    if HID_CLASSIFY:
        if src != (TMP/"libsrc/inject26.var53c37e-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37e source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37f_hid.py"))["classify"](src)
    if HID_SINGLE:
        if src != (TMP/"libsrc/inject26.var53c37f-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37f source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37f1_hid.py"))["single"](src)
    if HID_PROBE_G:
        if src != (TMP/"libsrc/inject26.var53c37f1-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37f1 source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37g_hid.py"))["instrument"](src)
    if HID_PRIORITY_G:
        if src != (TMP/"libsrc/inject26.var53c37g-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37g source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37g1_hid.py"))["adjust"](src)
    if HID_TIMING_H:
        if src != (TMP/"libsrc/inject26.var53c37g1-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37g1 source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37h_hid.py"))["timing"](src)
    if HID_OBSERVE_I:
        if src != (TMP/"libsrc/inject26.var53c37h-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37h source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37i_hid.py"))["observe"](src)
    if HID_EARLY_J:
        if src != (TMP/"libsrc/inject26.var53c37i-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37i source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37j1_hid.py"))["early"](src)
    if DISPLAY_L:
        if src != (TMP/"libsrc/inject26.var53c37j1-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37j1 source")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37l_display.py"))["display"](src)
    if DISPLAY_N:
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37n_display.py"))["display"](src)
    if Y1:
        if src != (TMP/"libsrc/inject26.var53c37l-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected c37l source for y1")
        src=runpy.run_path(str(ROOT/"tools/manet_var53c37y_display.py"))["observe"](src)
        if Z2:
            src=runpy.run_path(str(ROOT/"tools/manet_var53c37z2_display.py"))["stage"](src, Z2A, Z2B)
            if Z3:
                if src != (TMP/"libsrc/inject26.var53c37z2b-ready.c").read_text(encoding="utf8"):
                    raise ValueError("Unexpected z2b source for z3")
                src=runpy.run_path(str(ROOT/"tools/manet_var53c37z3_display.py"))["stage"](src)
        elif Z:
            src=runpy.run_path(str(ROOT/"tools/manet_var53c37z_display.py"))["stage"](src, Z1)
    if Z6:
        if src != (TMP/"libsrc/inject26.var53c37z3-ready.c").read_text(encoding="utf8"):
            raise ValueError("Unexpected z3 source")
        point = "static void\nmanet_y1_dump(void *unused)"
        arm = "__atomic_store_n(&y1_stop, 1u, __ATOMIC_RELEASE);"
        assert src.count(point)==src.count(arm)==1
        src = src.replace(point, """extern void z6_probe(void (*)(const char *, ...));
static void z6_start(void *unused) { z6_probe(say); }
""" + point).replace(arm,arm + """
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC),
        dispatch_get_global_queue(QOS_CLASS_UTILITY,0),NULL,z6_start);""")
    if SOURCE.exists() and SOURCE.read_text(encoding="utf8") != src:
        raise ValueError("Existing source differs")
    if not SOURCE.exists():
        SOURCE.write_text(src, encoding="utf8")
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    command = [sys.executable, "-B", (ROOT / "tools/manet-var53c37z-build-lib.py" if Z else TMP / "build_iso_variant.py"), SOURCE, OUTPUT]
    if CONNECT:
        command.append("--optimize-size")
    subprocess.run(command, check=True)


def resized_inode(vol, inode, new_length, builder):
    """Adjust the logical size of a plain file within its existing allocation."""
    apfs = builder["apfs"]
    target = inode.obj_id, apfs.TYPE_INODE
    def key(node, j):
        x = struct.unpack_from("<Q", node.key(j))[0]
        return x & apfs.OBJ_ID_MASK, x >> apfs.OBJ_TYPE_SHIFT
    node = vol.tree.root
    while not node.is_leaf:
        slot = max(j for j in range(node.nkeys) if key(node, j) <= target)
        node = vol.tree.child(node, slot)
    slot, = [j for j in range(node.nkeys) if key(node, j) == target]
    _, value = node.entry(slot)
    stream = inode.xf[apfs.INO_EXT_TYPE_DSTREAM]
    page = bytearray(node.blk)
    checksum = builder["mkapfs"].fletcher64
    if (page.count(value) != 1 or value.count(stream) != 1 or
            struct.unpack_from("<Q", page)[0] != checksum(page)):
        raise ValueError("Ambiguous or corrupt inode record")
    struct.pack_into("<Q", page, page.index(value) + value.index(stream), new_length)
    struct.pack_into("<Q", page, 0, checksum(page))
    return node.addr * len(page), bytes(page)


def image():
    # hakios/ is --plain. Only replace our library in a fresh copy.
    builder = runpy.run_path(str(ROOT / "tools/container-image.py"))
    apfs, files, lib = (builder[x] for x in ("apfs", "image_files", "LIB"))
    base = TMP / "var49y/system.apfs"
    expected = builder["prepare"](base.parent)
    if READY:
        base = TMP / "var50b/system.apfs"
        expected[lib] = (TMP / "libhakios26.var50a-native.dylib").read_bytes()
        comm = runpy.run_path(str(ROOT / "tools/restore-commcenter.py"))
        expected[comm["program"]] = comm["stock"].read_bytes()
    if CONNECT:
        base = TMP / "var51b/system.apfs"
        expected[lib] = (TMP / "libhakios26.var51b-native.dylib").read_bytes()
    original, new = expected[lib], OUTPUT.read_bytes()
    marker = b"manet-connect:" if CONNECT else b"manet display prepare complete"
    if marker not in new:
        raise ValueError("Invalid replacement")
    runpy.run_path(str(ROOT / "tools/test_tramp_signature.py"))["checked_pages"](new)
    edits = {}
    archive = apfs.Container(str(base))
    try:
        vol = apfs.pick_volume(archive, None)
        inode = vol.inode(vol.lookup("/" + lib)[0])
        [(logical, size, block)] = vol.extents(inode.private_id)
        if logical or not block or size < len(new) or inode.xattrs or inode.contents() != original:
            raise ValueError("Expected the original plain library in a single extent")
        start = block * archive.block_size
        if len(original) != len(new):
            pos, page = resized_inode(vol, inode, len(new), builder)
            edits[pos] = page
        edits[start] = new.ljust(len(original), b"\0")
    finally:
        archive.close()
    out = TMP / VARIANT
    out.mkdir(exist_ok=True)
    target = out / "system.apfs"
    src_hash, dst_hash = hashlib.sha256(), hashlib.sha256()
    with base.open("rb") as src, target.open("xb") as dst:
        for pos, replacement in sorted(edits.items()):
            while src.tell() < pos:
                part = src.read(min(4 << 20, pos - src.tell()))
                if not part:
                    raise EOFError("Missing extent")
                src_hash.update(part)
                dst_hash.update(part)
                dst.write(part)
            old = src.read(len(replacement))
            if pos == start and old != original.ljust(len(new), b"\0"):
                raise ValueError("Library offset or tail mismatch")
            src_hash.update(old)
            dst_hash.update(replacement)
            dst.write(replacement)
        while part := src.read(4 << 20):
            src_hash.update(part)
            dst_hash.update(part)
            dst.write(part)
    want = ("679e2fbffac66cc7ea2fed8d7d532edfb25853a055b350e57f4cca2c3d88f5ed" if CONNECT else
            "a3e3edb4581fff74e306844dfe0a36bbaffb34017c87fd25eb6aa536d2a31cff" if READY else
            "812a45be67000e5f4c54b10f4bc7346ee448f5fa309d1e5dfede5473a1da5971")
    if src_hash.hexdigest() != want:
        raise ValueError("Unexpected input image")
    expected[lib] = new
    if files(target, expected) != expected:
        raise ValueError("Readback mismatch")
    (out / "verified.sha256").write_text(dst_hash.hexdigest() + "\n")
    print(target, dst_hash.hexdigest(), "readback OK")


if __name__ == "__main__":
    args = [s for s in sys.argv[1:] if s not in ("--retry", "--ready", "--scene", "--connect", "--hid", "--hid-wait", "--hid-direct", "--scene-ready", "--late-ready", "--early-direct", "--hid-settle", "--hid-recover", "--hid-reader", "--hid-batch", "--hid-gate", "--hid-delay", "--hid-connected", "--hid-discover", "--hid-ack", "--hid-classify", "--hid-single", "--hid-probe-g", "--hid-priority-g", "--hid-timing-h", "--hid-observe-i", "--hid-early-j", "--display-l", "--display-n", "--y1", "--y1a", "--y1b", "--z", "--z1", "--z2", "--z2a", "--z2b", "--z3", "--z6", "--z7", "--z8")]
    if args == ["--image"]:
        image()
    elif not args:
        build()
    else:
        raise SystemExit("Usage: manet-display.py [--retry|--ready|--scene|--connect|--hid] [--image]")

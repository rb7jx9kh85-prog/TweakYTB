#import <Foundation/Foundation.h>
#include <arpa/inet.h>

static NSString *endpoint;

static NSURLRequest *localRequest(NSURLRequest *request) {
    NSURL *url = [request URL];
    NSString *path = [url path];
    if (![[request HTTPMethod] isEqualToString:@"GET"] ||
        ![[url scheme] isEqualToString:@"http"] ||
        ![[url host] isEqualToString:@"gdata.youtube.com"] ||
        [url user] || [url password] || [url port] ||
        [request valueForHTTPHeaderField:@"Authorization"] ||
        [request HTTPBody] || [request HTTPBodyStream] ||
        !([path isEqualToString:@"/feeds/api/videos"] ||
          [path hasPrefix:@"/feeds/api/videos/"] ||
          [path hasPrefix:@"/feeds/api/standardfeeds/"] ||
          ([path hasPrefix:@"/feeds/api/users/"] && [path hasSuffix:@"/uploads"])))
        return request;

    NSCharacterSet *invalid = [[NSCharacterSet characterSetWithCharactersInString:
        @"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/_-"] invertedSet];
    if ([path rangeOfCharacterFromSet:invalid].location != NSNotFound) return request;
    NSMutableArray *parts = [NSMutableArray array];
    NSArray *allowed = [NSArray arrayWithObjects:@"q",@"vq",@"start-index",@"max-results",nil];
    for (NSString *part in [[url query] componentsSeparatedByString:@"&"]) {
        NSArray *pair = [part componentsSeparatedByString:@"="];
        if ([pair count]==2 && [allowed containsObject:[pair objectAtIndex:0]])
            [parts addObject:part];
    }
    NSString *dest = [endpoint stringByAppendingString:path];
    if ([parts count])
        dest = [dest stringByAppendingFormat:@"?%@",[parts componentsJoinedByString:@"&"]];
    NSURL *target = [NSURL URLWithString:dest];
    if (!target) return request;
    NSMutableURLRequest *clean = [NSClassFromString(@"NSMutableURLRequest") requestWithURL:target
        cachePolicy:NSURLRequestReloadIgnoringLocalCacheData timeoutInterval:12];
    [clean setHTTPShouldHandleCookies:NO];
    return clean;
}

#include <objc/runtime.h>
#include <dlfcn.h>

static IMP originalInit, originalStart, originalSync;

static id initRequest(id obj, SEL sel, NSURLRequest *req, id delegate) {
    return ((id (*)(id,SEL,id,id))originalInit)(obj,sel,localRequest(req),delegate);
}
static id startRequest(id obj, SEL sel, NSURLRequest *req, id delegate, BOOL start) {
    return ((id (*)(id,SEL,id,id,BOOL))originalStart)(obj,sel,localRequest(req),delegate,start);
}
static id syncRequest(id obj, SEL sel, NSURLRequest *req, NSURLResponse **resp, NSError **err) {
    return ((id (*)(id,SEL,id,NSURLResponse **,NSError **))originalSync)(obj,sel,localRequest(req),resp,err);
}

static void installHooks(void) {
    typedef void (*Hook)(Class,SEL,IMP,IMP *);
    Hook hook = (Hook)dlsym(RTLD_DEFAULT,"MSHookMessageEx");
    Class cls = NSClassFromString(@"NSURLConnection");
    SEL a = @selector(initWithRequest:delegate:);
    SEL b = @selector(initWithRequest:delegate:startImmediately:);
    SEL c = @selector(sendSynchronousRequest:returningResponse:error:);
    if (!hook || !class_getInstanceMethod(cls,a) || !class_getInstanceMethod(cls,b)
              || !class_getClassMethod(cls,c)) return;
    hook(cls,a,(IMP)initRequest,&originalInit);
    hook(cls,b,(IMP)startRequest,&originalStart);
    hook(object_getClass(cls),c,(IMP)syncRequest,&originalSync);
    NSLog(@"Revival313: hooks installed");
}

__attribute__((constructor)) static void initializeRevival(void) {
    NSAutoreleasePool *pool = [[NSAutoreleasePool alloc] init];
    if ([[[NSBundle mainBundle] bundleIdentifier] isEqualToString:@"com.apple.youtube"]) {
        NSDictionary *settings = [NSDictionary dictionaryWithContentsOfFile:
            @"/var/mobile/Library/Preferences/ch.revival.youtube313.plist"];
        id host = [settings objectForKey:@"Host"];
        struct in_addr addr;
        if ([host isKindOfClass:[NSString class]] && inet_pton(AF_INET,[host UTF8String],&addr)==1) {
            unsigned int ip = ntohl(addr.s_addr);
            if ((ip>>24)==10 || (ip>>20)==0xac1 || (ip>>16)==0xc0a8) {
                endpoint = [[NSString alloc] initWithFormat:@"http://%s:4000",inet_ntoa(addr)];
                installHooks();
            }
        }
    }
    [pool drain];
}

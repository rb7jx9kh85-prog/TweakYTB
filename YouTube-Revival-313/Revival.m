#import <Foundation/Foundation.h>
#include <arpa/inet.h>

static NSString *endpoint;

static NSURLRequest *localRequest(NSURLRequest *request) {
    NSURL *url = [request URL];
    NSString *path = [url path];

    if (![[request HTTPMethod] isEqualToString:@"GET"] ||
        ![[url scheme] isEqualToString:@"http"] ||
        (![[url host] isEqualToString:@"gdata.youtube.com"] &&
         ![[url host] isEqualToString:@"iphone-wu.apple.com"]) ||
        [path hasPrefix:@"/feeds/api/users/default/"] ||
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
    NSURL *target = [NSClassFromString(@"NSURL") URLWithString:dest];
    if (!target) return request;
    NSMutableURLRequest *clean = [NSClassFromString(@"NSMutableURLRequest") requestWithURL:target
        cachePolicy:NSURLRequestReloadIgnoringLocalCacheData timeoutInterval:12];
    [clean setHTTPShouldHandleCookies:NO];
    NSLog(@"Revival313: redirected feed");
    return clean;
}

#include <objc/runtime.h>
#include <dlfcn.h>

@protocol RevivalResults
- (void)searchRequest:(id)request receivedVideos:(NSArray *)videos
           startIndex:(unsigned)start videosRemaining:(unsigned)remaining;
@end

@protocol RevivalFeed
- (void)setDelegate:(id)delegate;
- (int)parseData:(NSData *)data;
- (void)didParseData;
- (void)failWithError:(NSError *)error;
@end

// Only public LAN feeds. Apple account and authentication requests use the original path.
@interface RevivalTransfer : NSObject {
    id<RevivalFeed> feed;
    NSMutableData *body;
    NSInteger status;
    BOOL list;
    unsigned start;
}
- (void)start:(NSURLRequest *)request feed:(id)owner delegate:(id)delegate;
@end

@implementation RevivalTransfer
- (void)start:(NSURLRequest *)request feed:(id)owner delegate:(id)delegate {
    NSString *path = [[request URL] path];
    list = ![path hasPrefix:@"/feeds/api/videos/"] || [path hasSuffix:@"/related"]
        || [path isEqualToString:@"/feeds/api/videos/"];
    start = 1;
    for (NSString *part in [[[request URL] query] componentsSeparatedByString:@"&"]) {
        if ([part hasPrefix:@"start-index="]) start = MAX(1,[[part substringFromIndex:12] intValue]);
    }
    feed = [owner retain];
    [feed setDelegate:delegate];
    body = [NSClassFromString(@"NSMutableData") new];
    if (![NSClassFromString(@"NSURLConnection") connectionWithRequest:request delegate:self])
        [self connectionDidFinishLoading:nil];
}
- (NSURLRequest *)connection:(NSURLConnection *)connection willSendRequest:(NSURLRequest *)request
            redirectResponse:(NSURLResponse *)response {
    return response ? nil : request;
}
- (BOOL)connectionShouldUseCredentialStorage:(NSURLConnection *)connection { return NO; }
- (void)connection:(NSURLConnection *)connection didReceiveAuthenticationChallenge:(NSURLAuthenticationChallenge *)challenge {
    [[challenge sender] cancelAuthenticationChallenge:challenge];
}
- (void)connection:(NSURLConnection *)connection didReceiveResponse:(NSHTTPURLResponse *)response {
    status = [response statusCode];
}
- (void)connection:(NSURLConnection *)connection didReceiveData:(NSData *)data {
    if ([body length]+[data length] <= 2097152) [body appendData:data];
    else status = 413;
}
- (void)connection:(NSURLConnection *)connection didFailWithError:(NSError *)error {
    NSLog(@"Revival313: LAN error %ld",(long)[error code]);
    [feed failWithError:error];
}
- (void)connectionDidFinishLoading:(NSURLConnection *)connection {
    int result = status==200 && [body length] ? [feed parseData:body] : -1;
    NSLog(@"Revival313: HTTP %ld parse %d",(long)status,result);
    // 7E18 parses unplayable notices, then removes them in didParseData.
    // Keep those rows in lists only. Never manufacture a playable reference.
    if (result==0 && list) {
        Class cls = NSClassFromString(@"YTFeedRequest");
        Ivar items = class_getInstanceVariable(cls,"_videos");
        Ivar target = class_getInstanceVariable(cls,"_delegate");
        id receiver = target ? object_getIvar((id)feed,target) : nil;
        NSArray *rows = items ? object_getIvar((id)feed,items) : nil;
        if ([rows isKindOfClass:[NSArray class]] &&
            [receiver respondsToSelector:@selector(searchRequest:receivedVideos:startIndex:videosRemaining:)]) {
            NSArray *snapshot = [NSArray arrayWithArray:rows];
            unsigned last = start-1 + [snapshot count];
            Ivar count = class_getInstanceVariable(cls,"_totalResults");
            unsigned total = count && *ivar_getTypeEncoding(count)=='I' ?
                *(unsigned *)((char *)feed+ivar_getOffset(count)) : last;
            unsigned remaining = [snapshot count] && total>last ? total-last : 0;
            NSLog(@"Revival313: list %u",(unsigned)[snapshot count]);
            [(id<RevivalResults>)receiver searchRequest:feed receivedVideos:snapshot startIndex:start videosRemaining:remaining];
            return;
        }
    }
    if (result==0) [feed didParseData];
    else [feed failWithError:[NSError errorWithDomain:@"Revival313" code:status userInfo:nil]];
}
- (void)dealloc {
    [(id)feed release];
    [body release];
    [super dealloc];
}
@end

static IMP originalFeed;

static void loadFeed(id obj, SEL sel, NSURLRequest *request, id delegate, BOOL accountRequired) {
    if (!accountRequired && [obj isKindOfClass:NSClassFromString(@"YTSearchRequest")]) {
        NSURLRequest *local = localRequest(request);
        if (local != request) {
            RevivalTransfer *transfer = [[RevivalTransfer alloc] init];
            [transfer start:local feed:obj delegate:delegate];
            [transfer release];
            return;
        }
    }
    ((void (*)(id,SEL,id,id,BOOL))originalFeed)(obj,sel,request,delegate,accountRequired);
}

static void installHooks(void) {
    typedef void (*Hook)(Class,SEL,IMP,IMP *);
    Hook hook = (Hook)dlsym(RTLD_DEFAULT,"MSHookMessageEx");
    Class cls = NSClassFromString(@"YTFeedRequest");
    SEL sel = NSSelectorFromString(@"loadRequest:withDelegate:accountAuthRequired:");
    if (!hook || !cls || !class_getInstanceMethod(cls,sel)) return;
    hook(cls,sel,(IMP)loadFeed,&originalFeed);
    NSLog(@"Revival313: feed hook installed");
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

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
    NSMutableURLRequest *clean = [NSMutableURLRequest requestWithURL:target
        cachePolicy:NSURLRequestReloadIgnoringLocalCacheData timeoutInterval:12];
    [clean setHTTPShouldHandleCookies:NO];
    return clean;
}

%hook NSURLConnection
- (id)initWithRequest:(NSURLRequest *)req delegate:(id)delegate {
    return %orig(localRequest(req), delegate);
}
- (id)initWithRequest:(NSURLRequest *)req delegate:(id)delegate startImmediately:(BOOL)start {
    return %orig(localRequest(req), delegate, start);
}
+ (NSData *)sendSynchronousRequest:(NSURLRequest *)req returningResponse:(NSURLResponse **)resp error:(NSError **)err {
    return %orig(localRequest(req), resp, err);
}
%end

%ctor {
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
                %init;
            }
        }
    }
    [pool drain];
}

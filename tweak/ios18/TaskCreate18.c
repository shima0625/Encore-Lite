// swift_task_create for apps built with a newer Swift, on iOS 18.6's concurrency library.
//
// Newer compilers give every new task a record of kind 6 (the task executor it prefers, owned), also when the app names none: the
// record's executor is then nil. Newer libraries pass over such a record; iOS 18.6's reads the type of the executor without looking,
// and the app stops at address 0 (Claude: swift_getObjectType from swift_task_create_commonImpl, libswift_Concurrency + 0x62db4).
// A record with no executor is made one of a kind the library passes over; the task then has no preference, as the app asked.
// Rewritten apps reach this through forced.txt (OWN in ../ios17/build_compat.py).
#include <dlfcn.h>
#include <stddef.h>
#include <stdint.h>

typedef struct Record {
    size_t flags;               // the kind in the low byte
    struct Record *parent;
    const void *identity;       // kind 6: the executor, then its witness table
} Record;
typedef struct { void *task, *context; } TaskAndContext;
typedef __attribute__((swiftcall)) TaskAndContext (*Create)(size_t, Record *, const void *, void *, void *);

enum { kOwnedTaskExecutor = 6, kPassedOver = 0x7f };

__attribute__((swiftcall, visibility("default")))
TaskAndContext swift_task_create(size_t flags, Record *options, const void *futureResultType, void *function, void *context) {
    static Create original;
    if (!original) {
        void *concurrency = dlopen("/usr/lib/swift/libswift_Concurrency.dylib", RTLD_LAZY | RTLD_NOLOAD);
        original = (Create)(concurrency ? dlsym(concurrency, "swift_task_create") : 0);
    }
    for (Record *r = options; r; r = r->parent)
        if ((r->flags & 0xff) == kOwnedTaskExecutor && !r->identity) r->flags = (r->flags & ~(size_t)0xff) | kPassedOver;
    return original(flags, options, futureResultType, function, context);
}

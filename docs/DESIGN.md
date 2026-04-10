# Design Considerations

## URL Data Model

Relational data model in postgres.
* Atomic transactions to prevent duplicate records from coexisting; enforce one short code per long URL.

* `id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)`
    * Small, cheap to store.
    * Simplest PK pattern
    * The core of the base62 encoding strategy to generate short codes and derive entries from existing short codes.
* `long_url: Mapped[str] = mapped_column(String, nullable=False, unique=True)`
    * This will be a potentially large field.
    * The unique index already imposes a cost of spatial storage. The tradeoff we are hoping for is that the spatial cost of the index will be compensated by not needing to create multiple rows for the same URL: we can serve from the same row accordingly.
    * The schema enforces a limit of 500 characters. We don't enforce it at the DB level for ease of changing this requirement later without migrating the data model.
    * See [Future Considerations](#future-considerations) below for more thoughts on scaling.
* `short_code: Mapped[str | None] = mapped_column(String, nullable=True, unique=True)`
    * Unique index here is critical to guarantee one short code only points to one long_url.
    * 3 characters minimum, 6 characters maximum, guarantees low storage.

## ShortCode Generation Algorithm:

Short codes are derived from `id` but use an offset so that we don't have too-short short-codes (e.g. single characters).

The core drawback for this base62 encoding strategy is that the URLs are not very obfuscated. If an individual knows the offset and the base-62 strategy they can walk the database easily. But this is a tradeoff we readily embrace:
* We already tell users that short codes have already been generated for long_urls
* We prefer to save space in our database, not only for scaling purposes, but also in the event that e.g. a DoS attack tries to create a million short codes for the same long URL.
* A design like this is also well suited for archival purposes, which assumes short_code -> long_url translations that will persist for the life of the service.

Alternate design: if we wanted a service that obfuscated the URLs with more entropy; and generated different short codes for users who request the same URL; we would likely implement some version of hashing with a salt instead of using base62; and possibly expire the URLs after a certain amount of time to ease the implementation and cost of this functionality.

## Future Considerations
Comments throughout this service try to call out the changes required for bringing this prototype to production. Other considerations:

* If read load is high on this service, we may consider implementing a cache layer to serve frequently-accessed information to the user (e.g. redis)
* Postgres will allow 2,147,483,647 rows for the current primary-key integer (4-byte-signed) implementation. If we need to service more we should migrate to BigInteger (8-byte signed), allowing 9,223,372,036,854,775,807 rows.
* The more urgent bottleneck for scaling will likely be the long_url index, given the large size of each of the entries. If we keep entries at 500 characters each, we stay within the b-tree index size requirement per entry; but traversing the btree is going to require many more operations if each page can only hold so many large_urls. We can circumvent this with a hash-index implementation, but that does not support unique-enforcement out of the box.
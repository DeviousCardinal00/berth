# Features

One line per feature, marked `[x]` when done. Grouped by domain area.

## Carriers
1. [x] Create a carrier with name, SCAC, and contact details
2. [x] Normalize SCAC codes to uppercase
3. [x] Reject duplicate SCAC codes with a conflict error
4. [x] Look up a carrier by ID (404 when missing)
5. [x] Look up a carrier by SCAC
6. [x] List carriers sorted by name
7. [x] Filter carrier list to active only
8. [x] Update carrier fields (partial patch)
9. [x] Activate / deactivate a carrier
10. [x] Delete a carrier
11. [x] Add a contact to a carrier
12. [x] Remove a contact from a carrier
13. [x] Search carriers by name or SCAC (case-insensitive)
14. [x] Aggregate per-carrier operational summary
15. [x] Count active carriers

## Docks & Assignment Rules
16. [x] Create a dock with code, name, and type
17. [x] Validate dock type (receiving/shipping/dual)
18. [x] Reject duplicate dock codes
19. [x] List docks sorted by code, active-only filter
20. [x] Update dock properties
21. [x] Delete a dock
22. [x] Add a dock assignment rule (carrier/operation/trailer/priority)
23. [x] List assignment rules ordered by priority
24. [x] Delete an assignment rule
25. [x] Toggle an assignment rule enabled/disabled
26. [x] Match assignment rule by carrier, operation, and trailer
27. [x] Resolve catch-all (default) dock rules
28. [x] Check whether a dock is free in a time window
29. [x] List docks that support a given operation
30. [x] Count docks by dock type
31. [x] Count assignment rules per dock

## Yards
32. [x] Create a yard with code and bay capacity
33. [x] Reject duplicate yard codes
34. [x] Add a bay to a yard
35. [x] Reject duplicate bay numbers within a yard
36. [x] Assign a trailer to a bay (occupies it)
37. [x] Reject assigning to an occupied bay
38. [x] Release a bay
39. [x] Count available (free) bays
40. [x] Check whether a yard has space
41. [x] Compute yard occupancy percentage
42. [x] Locate a bay by trailer number
43. [x] List occupied bays
44. [x] Check whether a yard is at capacity
45. [x] Count bays in a yard
46. [x] Filter yards by partial code

## Appointments
47. [x] Create an appointment for a carrier
48. [x] Validate operation (receiving/shipping)
49. [x] Validate scheduled window (end after start)
50. [x] Reject booking for an inactive carrier
51. [x] Detect and reject overlapping dock appointments
52. [x] List appointments with filters (carrier, dock, status, date range)
53. [x] Update appointment fields (partial patch)
54. [x] Reject updates on terminal (cancelled/completed/no-show) appointments
55. [x] Schedule an appointment (requested -> scheduled)
56. [x] Cancel an appointment
57. [x] Mark an appointment as no-show
58. [x] Complete an appointment
59. [x] Enforce valid status transitions
60. [x] Assign a dock explicitly
61. [x] Assign a dock automatically (rules + fallback)
62. [x] Reject assigning a dock incompatible with the operation
63. [x] Reschedule an appointment to a new window
64. [x] List appointments for a carrier
65. [x] Count appointments by status
66. [x] Compute appointment duration in minutes
67. [x] Bulk-cancel multiple appointments
68. [x] Find appointments by trailer number
69. [x] List upcoming (non-terminal) appointments
70. [x] List appointments overlapping a given appointment
71. [x] Paginate appointment listings with metadata

## Gate Check-in/out
72. [x] Check a truck in (stamps check-in time)
73. [x] Reject double check-in
74. [x] Reject check-in of a cancelled appointment
75. [x] Mark a truck as at-dock
76. [x] Reject at-dock before check-in
77. [x] Check a truck out (completes the appointment)
78. [x] List on-site (checked-in) appointments
79. [x] Calculate on-site dwell time in minutes
80. [x] Verify trailer number on check-in
81. [x] Check in with trailer verification in one step

## Receiving
82. [x] Create a receiving order
83. [x] Add a line (SKU + expected quantity) to an order
84. [x] Reject lines for unknown SKUs
85. [x] Reject negative expected quantities
86. [x] Transition an order through in-transit -> at-dock -> received
87. [x] Receive quantities against a line
88. [x] Reject receipts exceeding expected quantity
89. [x] Finalize a receiving order (rejects shortages)
90. [x] Close an order allowing a shortage tolerance
91. [x] Cancel a receiving order
92. [x] Report per-line receiving discrepancy
93. [x] Check whether an order is fully received
94. [x] Compute total received units
95. [x] Compute total expected units
96. [x] Map received units by SKU
97. [x] Count receiving orders (optionally by status)

## Shipping
98. [x] Create a shipping order with optional BOL number
99. [x] Add a line (SKU + expected quantity) to an order
100. [x] Transition an order through picking -> staged -> at-dock -> shipped
101. [x] Ship quantities against a line
102. [x] Reject shipments exceeding expected quantity
103. [x] Stage an order (requires full pick)
104. [x] Mark an order shipped
105. [x] Generate a Bill of Lading number (idempotent)
106. [x] Cancel a shipping order (rejects shipped orders)
107. [x] List open (non-terminal) shipping orders
108. [x] Report shipped pallets per carrier
109. [x] Count shipping orders
110. [x] Map shipped units by SKU
111. [x] Compute total expected units

## Pallets & SKUs
112. [x] Create a SKU with description and unit of measure
113. [x] Reject duplicate SKU codes
114. [x] Look up a SKU by ID or code
115. [x] Deactivate a SKU
116. [x] Create a pallet with a unique auto-number
117. [x] Reject pallets referencing unknown SKUs
118. [x] Validate pallet quantity is non-negative
119. [x] Set pallet status (validated enumeration)
120. [x] Assign a pallet to a stock location
121. [x] Clear a pallet's location
122. [x] List pallets at a location
123. [x] Sum pallet quantities by SKU

## Inventory
124. [x] Create stock locations
125. [x] Reject duplicate location codes
126. [x] Record an inventory move (from/to locations)
127. [x] Validate moves require at least one location
128. [x] Compute on-hand quantity (receipts minus issues)
129. [x] Summarize a location's quantities by SKU
130. [x] Reverse a move with a compensating move
131. [x] Count moves (optionally by SKU)
132. [x] List moves filtered by SKU or location

## Detention & Demurrage
133. [x] Compute detention over a free-time window (per minute)
134. [x] Bill zero when within free time
135. [x] Bill only minutes beyond free time
136. [x] Reject negative free minutes
137. [x] Reject detention ending before it starts
138. [x] Compute demurrage by whole days
139. [x] Compute demurrage rounding up to whole days held
140. [x] Round billable minutes up to an increment
141. [x] List detention/demurrage records (filterable)
142. [x] Mark a record as invoiced
143. [x] Compute outstanding (unbilled) total
144. [x] Compute unbilled total per carrier
145. [x] Compute de-invoiced (already invoiced) amount

## Invoices & Credit Notes
146. [x] Create an invoice for a carrier
147. [x] Add invoice lines and recalculate totals
148. [x] Issue an invoice (draft -> issued)
149. [x] Record full payment
150. [x] Record partial payment with balance tracking
151. [x] Reject overpayment beyond balance
152. [x] Void an invoice
153. [x] Mark an invoice overdue
154. [x] Apply a percentage/flat tax to an invoice
155. [x] Apply a surcharge line to an invoice
156. [x] Invoice outstanding detention records for a carrier
157. [x] Create a credit note with reason
158. [x] Apply a credit note to reduce an invoice balance
159. [x] Report credit note open balance per carrier
160. [x] Remove an invoice line and recalculate
161. [x] List invoice history per carrier
162. [x] Compute total outstanding per carrier
163. [x] Count invoices by status

## Rates & Surcharges
164. [x] Create rates (per-hour/per-minute/flat)
165. [x] Create flat and percentage surcharges
166. [x] Apply a surcharge (flat or basis-points percentage)
167. [x] Calculate per-hour, per-minute, and flat billing
168. [x] Calculate progressive tiered rates
169. [x] Find the cheapest active rate of a type
170. [x] Activate / deactivate a rate
171. [x] List rates by type (sorted by amount)
172. [x] Activate / deactivate a surcharge
173. [x] Return a flat rate amount by code

## Holidays & Opening Hours
174. [x] Add a holiday (date and name)
175. [x] Reject duplicate holidays for the same date
176. [x] Remove a holiday
177. [x] List holidays filtered by year
178. [x] Check whether a date is a holiday
179. [x] Match recurring holidays across years
180. [x] List holidays in a year including recurring
181. [x] Configure opening hours per weekday
182. [x] Validate day-of-week range
183. [x] Determine whether the warehouse is open at a datetime
184. [x] Handle overnight opening windows
185. [x] Treat holidays as closed

## Time Zones
186. [x] Configure IANA time-zones per warehouse code
187. [x] Validate IANA time-zone names
188. [x] Convert a UTC datetime to warehouse-local time
189. [x] Compute current local time for a time zone
190. [x] Report UTC offset (hours) for a time zone
191. [x] List active time-zones
192. [x] Handle daylight-saving transitions via zoneinfo

## Audit Log
193. [x] Record audit entries with entity, action, and user
194. [x] Store structured change data as JSON
195. [x] List audit entries with filters (entity, action, user, since)
196. [x] Retrieve an entity's full history
197. [x] Retrieve the most recent entries
198. [x] Summarize audit counts by action

## Users & Roles
199. [x] Create roles with permissions
200. [x] Assign default permissions by role name
201. [x] Create users with salted password hashing
202. [x] Authenticate users (verify password)
203. [x] Set / reset user passwords
204. [x] Assign and change user roles
205. [x] Activate / deactivate a user
206. [x] List active users
207. [x] Check a user's effective permissions
208. [x] Count users

## API Keys
209. [x] Issue API keys (return raw key + stored hash)
210. [x] Validate a raw API key (correct + active + unexpired)
211. [x] Reject invalid keys
212. [x] Revoke an API key
213. [x] Track last-used timestamp
214. [x] Enforce key expiration

## Reports & CSV
215. [x] Appointments by status
216. [x] Appointments by operation (receiving/shipping)
217. [x] Appointments per carrier / volume report
218. [x] Invoice totals summary
219. [x] Detention totals by kind
220. [x] On-site truck count
221. [x] Daily appointment counts since a date
222. [x] Receiving and shipping summaries
223. [x] Invoice aging buckets (current/30/60/90/overdue)
224. [x] Hourly appointment timeline for a day
225. [x] Top carriers by appointment volume
226. [x] Revenue by carrier
227. [x] Utilization report since a date
228. [x] Export appointments, invoices, carriers, detention, SKUs as CSV

## Notifications (Outbox)
229. [x] Enqueue email notifications
230. [x] Enqueue webhook notifications
231. [x] List pending notifications
232. [x] Mark a notification sent
233. [x] Mark a notification failed (with retry count)
234. [x] Requeue failed notifications under retry limit
235. [x] Requeue all failed notifications
236. [x] Report notification status statistics
237. [x] Deliver all pending notifications in bulk

## Validation & Errors
238. [x] Domain error hierarchy (404/409/422/403)
239. [x] Validate SCAC, trailer, postal, and currency codes
240. [x] Validate integers (positive/non-negative/ranges)
241. [x] Validate enumeration membership
242. [x] Global FastAPI exception handler returning JSON errors

## Money & Time Utilities
243. [x] Integer minor-unit money (rounding, multiplication, percentage)
244. [x] Format minor units into currency strings
245. [x] Fixed-rate currency conversion
246. [x] Timezone-aware UTC normalization and serialization
247. [x] Business-day arithmetic (add, count, skip weekends)
248. [x] UTC-aware column type that survives SQLite round-trips

## Platform
249. [x] FastAPI application factory with lifespan startup
250. [x] Routers per domain area registered centrally
251. [x] Pagination helper with limits
252. [x] Health/status endpoints with record counts

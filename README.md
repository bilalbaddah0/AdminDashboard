# Web Bloom

Double-click **Start Web Bloom.cmd** and keep the window open. On this PC, visit http://127.0.0.1:8740/ and create the first owner account with your own unique password of 8 or more characters. The first local user to complete setup owns this database. Complete setup before allowing anyone else to use the PC. Save the password securely. There is no email recovery.

## Administration

- **Real websites** and **Demo websites** are business categories. All 39 reviewed shops start as demos until you explicitly move them. Open a site and choose **Move to real** or **Edit details**. Category never changes availability.
- **Licenses** lets you issue a one-year license per website, renew, suspend or reinstate it. Access runs from the selected start date until the start of the anniversary date in the PC's time zone. February 29 anniversaries fall on February 28 in a non-leap year. The last 30 days show as Expiring. Early renewal extends the current term. Late renewal starts today. Billing amount, next invoice and payment status are manual records and never initiate charges.
- **Users** lets the owner create clients, reset passwords, disable logins and assign View, Check and Requests permissions per site. Changes invalidate the client's sessions. Sign out or use another browser profile to test a client. An active license and a View assignment are both required. The site stays online after a license expires. License restrictions apply to the portal only.
- **Requests** collects pause, resume, renewal and support requests. Closing one updates the record only. **Activity** lists owner actions, local simulations and monitor history.
- **Website manager** opens http://127.0.0.1:8741/ with the same owner login. Sites combines the monitored inventory and local templates. Use Monitored or Local to see just one group. Local template pages run only while the manager is running. A paused page returns HTTP 503 and a deleted one returns 404. Trash saves a ZIP in Control/local-data and restores the record paused. These local drafts are separate from the 39 monitored sites and cannot be licensed to customers.
- Monitoring checks HTTPS, HTTP status and the expected shop name in the homepage title, without following redirects. It does not verify purchase flows or remote commits. Browser-scheduled checks require the dashboard tab to remain open.

## Local data and deployment

The dashboard is for a trusted local PC. Never expose these loopback ports directly. There is no hosted client portal or remote IIS tunnel. Store checks.sqlite3, Control/local-data and backups privately. Stop the services before making file backups. The database contains password hashes, session records, private notes and business data.

The separate WebBloom-IIS-Review.zip contains a .NET 10 controller for the Windows VPS and its reviewed hostname inventory. It has no account database or credentials. Extract outside web roots to an administrator-controlled directory. Launch WebBloom.exe elevated on the VPS for read-only inspection on 127.0.0.1 port 8742. The IIS.mode marker must remain present. The controller requires a temporary session code and defaults to rejecting writes. Live changes require separate explicit startup with --iis --enable-changes. Verify every site mapping and test with a disposable staging site first. A missing or shared binding, unknown folder, unexpected IIS name, or multiple applications can prevent management. New IIS sites use private loopback bindings. Pausing stops a site and disables auto-start. Trash requires an already paused site and keeps the stopped IIS registration and files. Backups capture site files and metadata, not external databases or a full server image. Restoring from Trash changes the local registration state, not files on disk.

## Development

Python 3.10+ with SQLite and .NET 10 ASP.NET Core Runtime. Rebuild with dotnet publish Manager/WebBloom.csproj -c Release -o Control while the manager is stopped. Run python -B test_dashboard.py and dotnet Control/WebBloom.dll --test. Run python -B test_integration.py with both services stopped. The tests use temporary isolated storage. The original review inventory is in sites.json. Only run inventory.py when rebuilding from the original review folders.

## Website controls

On Overview or Websites, use the row buttons or check several rows. Select page acts on the current page. Select all matching includes every filtered page. Changing the filter drops selections outside the results. Use the review dialog to check the names before confirming. A failure stops subsequent commands. Earlier successes are retained.

Live writes require an existing private loopback connection to the IIS controller at port 8742, the controller running with changes enabled on the VPS, and an owner session. Only connect through a trusted private channel. The Connect IIS prompt takes a temporary controller code. Do not enter a Windows password or DuckDNS token. The connection is stored in memory per owner session. Disconnect it after use. Never expose the controller port to the internet. In read-only or disconnected mode, dashboard actions cannot change public access. Website HTTP status and the IIS state are separate. Check status after a change.

Pause disables automatic IIS startup and stops the site. Delete archives the stopped site and marks it as deleted without removing its binding. Restore returns it to the paused list. Start is a separate step. Open DuckDNS opens the provider's domain list. None of these actions modify DNS.

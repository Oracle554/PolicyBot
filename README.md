# PolicyBot

Open this folder in PyCharm and select the existing project interpreter at `.venv\Scripts\python.exe`. Use the PolicyBot project folder as the working directory. Run `seed_demo.py` to fill missing Urban Threads sample policies. Running it again preserves existing rows. Right-click `app.py`, select **Run 'app'**, and open http://127.0.0.1:5000.

Select Urban Threads and ask “Can I return my purchase?” Enter a date within 30 days, select Yes for receipt and unused, and No for final sale. Send again to check eligibility. Changing the store clears the conversation. Try “What are your hours?” with each store to check business isolation.

The browser posts JSON to `/api/chat`, for example `{"business_id":1,"question":"What is the return policy?"}`. The response contains `answer` and, when more facts are needed, a `needed` list. Resubmit the same business and question with a `facts` object containing an ISO purchase date and boolean receipt, unused, and final_sale fields. Business IDs come from the page's store selector.

Run the tests in the PyCharm terminal with `.\.venv\Scripts\python.exe -m unittest discover -v`. Tests create temporary SQLite databases.

## Demonstrate a policy change

Run app.py in PyCharm. Select Urban Threads in chat and ask “What are your hours?” Open **Owner dashboard**, choose the same store, and click **View policies**. Note the original hours. Enter new hours and click **Save** beside Store hours. Follow **Try in chat** in the confirmation and ask the same question again. The new hours take effect immediately. Restore the original hours through the same form after your demonstration.


## Import a document and embed chat

In Owner dashboard select the business, choose View policies, then upload a UTF-8 TXT, Markdown or text-based PDF under 2 MB. For a quick test use two lines: “Returns within 14 days.” and “Store hours: Friday noon.” Preview the quoted suggestions, adjust any value, and save each field you approve. Readable PDFs up to 20 pages are supported. Extraction recognizes common statements and labeled lines; ambiguous or conflicting statements may require manual entry.

Under Website widget, open the store demo or copy the script snippet into a local HTML page. Ask the same store about its hours. The snippet needs the running PolicyBot server; a localhost URL works on the demo computer only.

## Floating store assistant

In PyCharm, open the PolicyBot project and run app.py using its .venv interpreter and project working directory. Visit http://127.0.0.1:5000/storefront and choose Ask PolicyBot. Try a starter question, close the panel, and reopen it to continue. The store link in the header switches storefronts.

Open http://127.0.0.1:5000/dashboard to select a business, preview a document, and explicitly save individual settings. Choose Open store demo and ask the question again. To embed the same launcher on another local HTML page, copy the one-script snippet under Website widget. The script loads chat from the running PolicyBot server. Existing iframe embeds still work.

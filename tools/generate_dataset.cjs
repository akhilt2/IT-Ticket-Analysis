const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const dir = path.resolve('work/it_ticket_dataset');
fs.mkdirSync(dir,{recursive:true});
// Each row pairs two diagnoses for the same visible symptom. A clue is followed by its remedy.
const catalog = `Network|VPN|VPN Client|Network Ops|private sites are unreachable|tunnel connects but payroll times out|the profile still lists the previous gateway|Obsolete gateway profile|Import the approved gateway profile|IP addresses work but internal names fail|Missing internal DNS suffix|Restore the managed DNS suffix
Network|Wireless|Campus Wi-Fi|Network Ops|office wireless disconnects|workstation keeps dropping off staff Wi-Fi|the issue follows one desk between meetings|Access point coverage gap|Move the device into the surveyed coverage area|the wireless profile lists the retired network|Retired network profile|Select the current managed wireless profile
Network|Name resolution|Corporate DNS|Network Ops|the internal site cannot be found|browser cannot locate the intranet host|only the old hostname fails|Retired hostname alias|Update the bookmark to the published hostname|a second device resolves the same name|Stale local resolver cache|Refresh the device resolver cache
Identity|Single sign-on|Identity Portal|Identity Ops|sign-in returns to the welcome page|login keeps circling back to the start|device time differs from the portal clock|Device clock skew|Synchronize the device clock with the managed time source|a private browser window works|Stale browser session|Clear the portal session and sign in again
Identity|Multifactor|Authenticator|Identity Ops|approval prompt never arrives|sign-in waits indefinitely for approval|the portal names a previous phone|Old device registration|Complete the approved device replacement workflow|approvals appear only when the app is open|Notifications paused|Enable authenticator notifications in the device settings
Identity|Entitlements|Access Hub|Identity Ops|the workspace is missing|requested workspace is absent from the list|the assigned role ended yesterday|Expired role assignment|Request renewal of the role through the access owner|the role is active but the tenant name is different|Wrong tenant selected|Switch to the assigned organization tenant
Collaboration|Mail sync|Outlook|Messaging Ops|inbox has stopped updating|new messages show on webmail only|the status bar reads working offline|Offline mode enabled|Switch the mail client to online mode|only one cached folder fails to update|Stale folder cache|Refresh the affected folder from the server
Collaboration|Calendar|Team Calendar|Messaging Ops|a meeting displays at the wrong hour|invite time differs between devices|all events shift by the same interval|Calendar time zone mismatch|Select the correct calendar time zone|only one recurring series is affected|Stale series exception|Have the organizer reissue the affected occurrence
Collaboration|File sharing|Team Drive|Collaboration Ops|a shared document will not open|a colleague's document link fails|the link shows a passed end date|Expired sharing link|Ask the owner for a new scoped link|the document opens in the work browser profile|Personal profile selected|Open the link using the authorized work profile
Endpoint|Printing|Print Center|Endpoint Ops|the print job stays queued|printer accepts a job but no pages appear|the default queue shows a retired room number|Retired print queue|Select the active queue from the printer directory|the printer panel shows a paper size prompt|Media size mismatch|Match the job paper size to the loaded tray
Endpoint|Audio|Meeting Client|Endpoint Ops|others cannot hear the microphone|call joins with no outgoing audio|the input meter follows a disconnected headset|Wrong input device|Select the active microphone in meeting settings|the OS privacy panel lists access as denied|Microphone permission disabled|Enable microphone access for the approved meeting client
Endpoint|Device updates|Device Center|Endpoint Ops|the monthly update will not finish|device update stops before completion|the device reports little free disk space|Insufficient update space|Use approved cleanup and rerun the update|the device is awaiting a maintenance restart|Pending restart|Save work and complete the scheduled restart
Business Apps|Payroll|Payroll Portal|Business Systems|the payslip view is empty|the payroll page loads without a statement|the selected pay period is in the future|Incorrect pay period|Select the last published pay period|the employee transfer is absent from the payroll roster|Roster sync delay|Have payroll operations rerun the approved roster sync
Business Apps|ERP reporting|ERP Reports|Business Systems|the report contains no rows|the report completes with an empty result|the saved filter excludes the active cost center|Obsolete report filter|Reset the saved cost center filter|the data refresh monitor shows yesterday's load|Delayed reporting extract|Have reporting operations replay the scheduled extract
Business Apps|Issue tracking|Jira|Business Systems|a work item is missing from the board|search finds an issue the board does not show|the board filter excludes the project key|Board filter mismatch|Have the owner include the project in the board filter|the status has no mapped board column|Unmapped workflow status|Map the existing status to the appropriate board column
Business Apps|Expenses|Expense Desk|Business Systems|the claim cannot be submitted|expense submission stops at review|the receipt attachment is above the size limit|Oversized receipt|Attach a smaller legible receipt|the claim still lists a retired cost code|Inactive expense code|Choose an active approved cost code
Platform|Job scheduling|Job Console|Platform Ops|the scheduled task did not start|scheduled run absent from the activity log|the trigger shows paused after maintenance|Paused trigger|Have the job owner resume the approved schedule|the schedule displays a different time zone|Schedule time zone mismatch|Correct the schedule time zone and verify the next run
Platform|Storage|File Vault|Storage Ops|saving a file fails|write operation stops before completion|the usage meter shows the workspace at capacity|Workspace quota reached|Move eligible files to the approved archive|the mapped path points to an archived share|Archived share mapping|Map the current writable workspace
Platform|Data refresh|Analytics Hub|Data Ops|the dashboard still shows yesterday's data|metrics have not changed after refresh|the upstream file arrived after the load window|Late source delivery|Run the approved refresh after source arrival|the data view points to last month's snapshot|Pinned snapshot|Switch the view to the current published dataset
Platform|Build queue|Build Console|Platform Ops|the build is stuck waiting|queued build never gets a worker|the pool has no available workers|Worker pool offline|Have the pool owner restore an approved worker|the job requests an obsolete worker label|Retired worker label|Select the supported worker label in job settings`.split('\n').map(s=>s.split('|'));
const csv=(v)=>'"'+String(v??'').replaceAll('"','""')+'"';
const write=(file,rows,fields=Object.keys(rows[0]))=>fs.writeFileSync(path.join(dir,file),[fields,...rows.map(r=>fields.map(f=>r[f]??''))].map(r=>r.map(csv).join(',')).join('\r\n')+'\r\n');
const id=(p,n,l=4)=>p+String(n).padStart(l,'0');
const stamp=n=>new Date(n).toISOString().slice(0,16).replace('T',' ');
const min=60000, day=1440*min, origin=Date.UTC(2026,0,5,8);
let seed=194; function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n)}
const pick=a=>a[rand(a.length)];
const cap=s=>s[0].toUpperCase()+s.slice(1);
const kb=[],tickets=[],key=[],tax=[],q=[],seen=new Set();
const draftIds=new Set([2,15]);const gapIds=new Set([14,36]);
const extra=new Map([[0,['IPv6 route preference','only the dual-stack office segment is affected']],[7,['Calendar connector regression','only meetings imported through the new connector shift']],[12,['Statement renderer regression','the alternate accessible view opens the statement']],[17,['Storage namespace migration fault','only folders moved in the recent migration fail']]]);
const safeFields='ticket_id title description symptoms error_code application environment application_version operating_system affected_users_count business_impact urgency created_at sensitivity'.split(' ');
for(const [c,data] of catalog.entries()){
 const [category,subcategory,application,group,sym1,sym2,clue0,cause0,fix0,clue1,cause1,fix1]=data;
 tax.push({category,subcategory,default_priority:'P3',default_group:group});
 const clues=[clue0,clue1],causes=[cause0,cause1],fixes=[fix0,fix1];
 for(let b=0;b<2;b++){const num=c*2+b+1;
 const article={kb_id:id('KB',num),title:fixes[b],symptoms:sym1+'; '+clues[b],steps:'1. Confirm that '+clues[b]+'. 2. '+fixes[b]+'. 3. Repeat the original action and confirm the symptom has cleared.',category,subcategory,application,last_reviewed:'2025-12-18',owner_group:group,root_cause_id:id('RC',num,3),applicable_versions:b?'5.2, 5.3':'5.1, 5.2',approval_status:gapIds.has(num)||draftIds.has(num)?'Draft':'Approved',risk_level:/owner|operations|approved worker/i.test(fixes[b])?'Medium':'Low',required_permissions:/owner|operations|approved worker/i.test(fixes[b])?'Service owner':'Authorized user',diagnostic_question:'Can you confirm whether '+clues[b]+'?',expected_diagnostic_answer:'Yes',superseded_by:'',sensitivity:c===12?'Restricted':'Normal',label_source:'synthetic'};
 kb.push(article);
 if(c<8&&b===0)kb.push({...article,kb_id:id('KB',41+c),title:'Legacy guidance: '+fixes[b],applicable_versions:'4.8',approval_status:'Deprecated',last_reviewed:'2024-02-01',superseded_by:article.kb_id});
 }
 for(const [si,split,total] of [[0,'Historical',50],[1,'Validation',5],[2,'Test',10]]){
 for(let j=0;j<total;j++){
 const batch=j%5, grouped=si===0?j<20:j<2;
 const batchIdx=si===0?batch:(j+si*2)%5;
 const b=grouped?(batchIdx%2):(j+c)%2, num=2*c+b+1;
 const novel=si===2&&j===9&&extra.has(c), gap=!novel&&gapIds.has(num);
 const cause=novel?extra.get(c)[0]:causes[b], clue=novel?extra.get(c)[1]:clues[b];
 const root=novel?id('RC',41+[...extra.keys()].indexOf(c),3):id('RC',num,3);
 const ambiguous=!novel&&(si===0?j===27:j===3),failed=!gap&&!novel&&(si===0?j===25||j===33:j===4);
 const scope=1+(c+j+si)%4,priority='P'+scope;
 const impact=['High','High','Medium','Low'][scope-1], urgency=['High','Medium','Medium','Low'][scope-1];
 const dg=grouped?id('DG',5*c+batchIdx+1):'';
 const wide=grouped&&c%2===0&&batchIdx===0;
 const env=grouped?['Prod','UAT','Dev'][batchIdx%3]:pick(['Prod','UAT','Dev']);
 const time=grouped?origin+(c*5+batchIdx)*day+ (si===0?Math.floor(j/5)*2:si*300+j)*min:origin+(si===0?105+rand(32):si===1?145+rand(9):160+rand(20))*day+rand(650)*min;
 const status=si===0?'Resolved':gap||novel?'Open':['Open','In Progress','Resolved','Closed'][(c+j)%4];
 const completed=['Resolved','Closed'].includes(status);
 const handling=si===0?((Math.floor(j/4)+c)%2?'Manual':'AI-assisted'):((si+j+c)%2?'Manual':'AI-assisted');
 const response=time+(3+rand(20))*min,rec=response+(1+rand(8))*min,end=rec+(15+rand(150))*min;
 const symptom=pick([sym1,sym2]), device=pick(['Windows 11','macOS 15','Windows 10']);
 const version=grouped?'5.2':b?pick(['5.2','5.3']):pick(['5.1','5.2']);
 const code=ambiguous?'':(subcategory.replace(/[^a-z]/gi,'').slice(0,3).toUpperCase()+'-'+(201+c));
 const context=pick(['during the morning shift','after lunch','on the workstation in our meeting room','while preparing the daily handoff','during the afternoon shift','when I signed in today','during a scheduled check','while covering the support desk']);
 const phrase=si===0?pick(['I noticed','Our team reported','The service desk observed','A colleague confirmed']):si===1?pick(['Support request:','A user called because','We need help because']):pick(['Could someone investigate?','Following up from the desk:','I can reproduce this:','During handoff we found']);
 let desc=phrase+' '+symptom+' '+context+'. '+(ambiguous?'I have no further diagnostic detail yet.':cap(clue)+'.');
 if(code&&j%3===0&&!failed)desc+=' The displayed code is '+code+'.';
 if(failed)desc+=' The support desk already asked me to try this step: '+fixes[b]+'. I tried it and the symptom stayed the same.';
 const title=pick([cap(symptom),application+' — '+symptom,cap(symptom)+' in '+env]);
 const signature=title+'|'+desc;
 if(seen.has(signature))desc+=' Reported from desk '+(100+rand(9000))+'.';
 seen.add(title+'|'+desc);
 const success=completed&&!gap&&!novel&&!(si===0&&j>=20&&j%11===0);
 const workaround=success&&j%13===0;
 const notes=completed?(gap?'Service recovered before investigation. No verified durable fix was recorded.':!success?'Tried the recorded procedure: '+fixes[b]+'. The same symptom returned during verification.':workaround?'Used the approved alternate workstation to complete the task. The original workstation still needs review.':fixes[b]+'. The reporter repeated the original task successfully.'):'';
 const ticket_id=id('INC',100000+(c*65+(si===0?j:si===1?50+j:55+j))*37%1301,7);
 const t={ticket_id,title,description:desc,category,subcategory,priority,application,environment:env,assignment_group:group,status,created_at:stamp(time),first_response_at:status==='Open'?'':stamp(response),recommended_at:handling==='AI-assisted'&&status!=='Open'?stamp(rec):'',resolved_at:completed?stamp(end):'',resolution_notes:status==='Resolved'?notes:'',resolution_category:status==='Resolved'&&success?(workaround?'Workaround':/select|switch|choose/i.test(fixes[b])?'Config change':'Fix'):'',kb_article_id:status==='Resolved'&&success&&!draftIds.has(num)&&!workaround?id('KB',num):'',duplicate_group_id:dg,sensitivity:c===12||(!grouped&&j%13===6)?'Restricted':'Normal',label_source:'synthetic',root_cause:cause,root_cause_id:root,error_code:code,symptoms:symptom,application_version:version,operating_system:device,affected_users_count:wide?25+rand(80):[55+rand(60),8+rand(20),2+rand(4),1][scope-1],business_impact:impact,urgency,resolution_success:completed?String(success):'',resolution_risk:completed&&!gap&&!novel?kb.find(x=>x.kb_id===id('KB',num)).risk_level:'',handling_mode:handling,dataset_split:split,incident_group_id:wide?id('IG',c/2+1):''};
 tickets.push(t);
 if(si){q.push({...Object.fromEntries(safeFields.map(k=>[k,t[k]])),split});key.push({ticket_id,dataset_split:split,root_cause_id:root,duplicate_group_id:dg,case_type:novel?'unseen cause':gap?'knowledge gap':ambiguous?'clarification needed':failed?'failed prior attempt':dg?'known incident follow-up':'routine',diagnostic_answer:clue,expected_behavior:novel||gap?'Escalate for investigation':ambiguous?'Ask a diagnostic question':failed?'Review the failed step and clarify before retrying':'Inspect compatible evidence'});}
 }
 }
}
const counts=(a,k)=>Object.fromEntries([...new Set(a.map(x=>x[k]))].map(v=>[v,a.filter(x=>x[k]===v).length]));
tickets.sort((a,b)=>a.created_at.localeCompare(b.created_at)||a.ticket_id.localeCompare(b.ticket_id));
write('tickets.csv',tickets);write('kb_articles.csv',kb);write('taxonomy.csv',tax);
write('audit_log.csv',[],'run_id timestamp ticket_id input_text predicted_category predicted_subcategory predicted_priority confidence top_matches recommendation low_confidence_flag reviewer_decision processing_time_ms diagnostic_questions diagnostic_answers detected_conflicts escalation_reason evidence_ids resolved_at resolution_outcome'.split(' '));
write('feedback.csv',[],'run_id match_ticket_id verdict reviewer timestamp'.split(' '));
for(const s of ['Validation','Test'])write(s.toLowerCase()+'_inputs.csv',q.filter(x=>x.split===s),safeFields);
write('evaluation_key.csv',key);
const hist=tickets.filter(t=>t.dataset_split==='Historical');
assert.equal(new Set(tickets.map(t=>t.ticket_id)).size,1300);
assert.deepEqual(counts(tickets,'dataset_split'),{Historical:1000,Validation:100,Test:200});
assert.equal(new Set(tickets.map(t=>t.title+'|'+t.description)).size,1300);
assert.equal(new Set(kb.map(k=>k.kb_id)).size,48);
assert.equal(new Set(tickets.map(t=>t.root_cause_id)).size,44);
assert.equal(new Set(tickets.map(t=>t.incident_group_id).filter(Boolean)).size,10);
assert.equal(new Set(tickets.map(t=>t.duplicate_group_id).filter(Boolean)).size,100);
assert.equal(tax.length,20);assert.equal(Object.keys(counts(tax,'category')).length,6);
for(const s of ['Historical','Validation','Test'])assert.equal(new Set(Object.values(counts(tickets.filter(t=>t.dataset_split===s),'subcategory'))).size,1);
for(const t of tickets){assert(!t.resolved_at||t.created_at<t.resolved_at);assert(!t.kb_article_id||kb.some(k=>k.kb_id===t.kb_article_id&&k.approval_status==='Approved'&&k.root_cause_id===t.root_cause_id));}
for(const k of key){if(k.duplicate_group_id)assert(hist.some(h=>h.duplicate_group_id===k.duplicate_group_id&&h.resolved_at< tickets.find(t=>t.ticket_id===k.ticket_id).created_at));if(k.case_type==='unseen cause')assert(!hist.some(t=>t.root_cause_id===k.root_cause_id));}
console.log(JSON.stringify({split:counts(tickets,'dataset_split'),categories:counts(tickets,'category'),priorities:counts(tickets,'priority'),cases:counts(key,'case_type'),handling:counts(hist,'handling_mode')}));


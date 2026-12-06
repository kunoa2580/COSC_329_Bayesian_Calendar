const el = id => document.getElementById(id);
const zone = "America/Vancouver";
const clock = value => new Date(value).toLocaleTimeString("en-CA", {timeZone:zone, hour:"2-digit", minute:"2-digit", hourCycle:"h23"});
let calendarState;
let calendarFocus;
let calendarVisit = 0;
let exam = null;
let plan = null;
let revision = 0;
let page = "exam";
let lastStep = "exam";

function status(message, error=false) {
    el("status").textContent = message;
    el("status").classList.toggle("error", error);
}
async function api(name, data={}) {
    const response = await fetch("/api/" + name, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
    const result = await response.json();
    if (!response.ok) throw Error(result.error);
    return result;
}
function clearPlan() {
    revision++;
    plan = null;
    sessionStorage.removeItem("studyPlan");
}
async function navigate() {
    let next = location.hash.slice(1);
    if (!["exam","mastery","decision","calendar","guide"].includes(next)) next = "exam";
    if (["exam","mastery","decision"].includes(page)) lastStep = page;
    if (next === "calendar") el("returnLink").href = "#" + lastStep;
    if (next === "guide") {
        el("guideBack").href = "#" + lastStep;
        el("guideFrame").src = "/model-guide";
    }
    page = next;
    for (const link of document.querySelectorAll(".step-nav a")) {
        if (link.hash === "#" + page) link.setAttribute("aria-current", "step");
        else link.removeAttribute("aria-current");
    }
    if (page === "mastery") {
        el("examNeeded").hidden = !!exam;
        el("generate").disabled = !exam;
        if (!exam) el("countdown").textContent = "";
    }
    if (page === "decision") {
        el("decisionResult").hidden = !plan;
        el("decisionEmpty").hidden = !!plan;
        if (!plan) {
            const link = document.createElement("a");
            link.href = exam ? "#mastery" : "#exam";
            link.textContent = exam ? "Go to Current Topic Mastery" : "Go to Exam start";
            el("decisionEmpty").replaceChildren(
                exam ? "Generate a plan with your current inputs to see your decision. " : "Save an exam and generate a plan to see your decision. ", link);
        }
    }
    status("");
    for (const step of ["exam","mastery","decision","calendar","guide"]) el(step+"Page").hidden = step !== page;
    el(page+"Page").querySelector("h1").focus();
    if (page === "calendar") {
        try {
            const visit = ++calendarVisit;
            calendarState = null;
            el("weekGrid").replaceChildren();
            el("weekRange").textContent = "";
            el("weekMessage").textContent = "Loading calendar…";
            const state = await api("state");
            if (page !== "calendar" || visit !== calendarVisit) return;
            calendarState = state;
            const nextEvent = state.events.find(event => Date.parse(event.end) > Date.parse(state.now));
            const today = state.now.slice(0,10);
            const nextDay = nextEvent && nextEvent.start.slice(0,10) > today ? nextEvent.start.slice(0,10) : today;
            showWeek((exam && el("day").value) || nextDay);
        } catch (error) {
            if (page === "calendar") {
                el("weekMessage").textContent = "";
                status(error.message,true);
            }
        }
    }
}
// Public event times already include the Vancouver offset. Use date-only UTC
// arithmetic for week navigation so a daylight-saving change never skips a date.
function shiftDay(day, count) {
    const date = new Date(day+"T12:00Z");
    date.setUTCDate(date.getUTCDate()+count);
    return date.toISOString().slice(0,10);
}
function dateLabel(day, options) {
    return new Date(day+"T12:00Z").toLocaleDateString("en-CA",{...options,timeZone:"UTC"});
}
function minuteOfDay(iso) {
    return Number(iso.slice(11,13))*60 + Number(iso.slice(14,16));
}
function calendarElement(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}
function eventsOn(day) {
    const slots = [];
    for (const event of calendarState.events) {
        if (event.kind === "rest") continue;
        const first = event.start.slice(0,10);
        const last = event.end.slice(0,10);
        if (day < first || day > last) continue;
        const top = day === first ? minuteOfDay(event.start) : 0;
        let bottom = day === last ? minuteOfDay(event.end) : 1440;
        // The repeated hour in autumn can end at an earlier wall-clock minute.
        if (first === last && bottom <= top && Date.parse(event.end) > Date.parse(event.start)) {
            bottom = Math.min(1440,top + (Date.parse(event.end)-Date.parse(event.start))/60000);
        }
        if (bottom > top) slots.push({event,top,bottom});
    }
    return slots.sort((a,b) => a.top-b.top || b.bottom-a.bottom);
}
// Concurrent events get distinct horizontal lanes; unrelated events use the full column.
function assignLanes(slots) {
    let group = [], ends = [], groupEnd = 0;
    for (const slot of slots) {
        if (slot.top >= groupEnd) {
            for (const item of group) item.width = ends.length;
            group = []; ends = [];
        }
        const free = ends.findIndex(end => end <= slot.top);
        slot.lane = free < 0 ? ends.length : free;
        ends[slot.lane] = slot.bottom;
        group.push(slot);
        groupEnd = Math.max(...ends);
    }
    for (const item of group) item.width = ends.length;
}
function showWeek(focus) {
    if (!calendarState) return;
    calendarFocus = focus;
    const weekday = new Date(focus+"T12:00Z").getUTCDay();
    const monday = shiftDay(focus,-((weekday+6)%7));
    const days = Array.from({length:7},(_,i) => shiftDay(monday,i));
    const slots = days.map(eventsOn);
    const all = slots.flat();
    const restDays = calendarState.events.filter(event =>
        event.kind === "rest" && days.includes(event.start.slice(0,10)));
    const startHour = Math.min(8,...all.map(s=>Math.floor(s.top/60)));
    const endHour = Math.max(21,...all.map(s=>Math.ceil(s.bottom/60)));
    const today = calendarState.now.slice(0,10);
    el("weekRange").textContent = dateLabel(monday,{month:"short",day:"numeric"}) + " – " + dateLabel(days[6],{month:"short",day:"numeric",year:"numeric"});
    el("weekMessage").textContent = all.length || restDays.length ? "" : "No events scheduled this week.";
    const grid = el("weekGrid");
    grid.replaceChildren();
    grid.style.setProperty("--hours",endHour-startHour);
    grid.append(calendarElement("div","week-head week-corner"));
    for (const day of days) {
        const head = calendarElement("div","week-head");
        head.append(calendarElement("span","",dateLabel(day,{weekday:"short"})),calendarElement("b","",String(Number(day.slice(8)))));
        if (day === today) head.classList.add("is-today");
        for (const event of restDays.filter(e => e.start.slice(0,10) === day)) {
            head.append(calendarElement("div","all-day-rest","All day · " + event.title));
        }
        grid.append(head);
    }
    const ruler = calendarElement("div","hour-ruler");
    for (let h=startHour;h<endHour;h++) ruler.append(calendarElement("div","",String(h).padStart(2,"0")+":00"));
    grid.append(ruler);
    const columns = [];
    for (const [i, day] of days.entries()) {
        const column = calendarElement("section","day-column");
        column.setAttribute("aria-label",dateLabel(day,{weekday:"long",month:"long",day:"numeric"}));
        assignLanes(slots[i]);
        for (const slot of slots[i]) {
            const e = slot.event;
            const kind = e.kind === "study" || e.kind === "exam" ? e.kind : "busy";
            const card = calendarElement("article","week-event "+kind);
            const interval = (day > e.start.slice(0,10) ? "00:00" : clock(e.start))+"–"+(day < e.end.slice(0,10) ? "24:00" : clock(e.end));
            card.title = e.title+" · "+interval;
            card.tabIndex = 0;
            card.setAttribute("aria-label",card.title);
            card.style.top = (slot.top/60-startHour)/(endHour-startHour)*100+"%";
            card.style.height = (slot.bottom-slot.top)/60/(endHour-startHour)*100+"%";
            card.style.left = slot.lane/slot.width*100+"%";
            card.style.width = "calc("+100/slot.width+"% - 2px)";
            card.append(calendarElement("strong","",e.title),calendarElement("span","",interval));
            column.append(card);
        }
        columns.push(column);
        grid.append(column);
    }
    const scroller = el("weekScroll");
    const index = days.indexOf(focus);
    scroller.scrollLeft = Math.max(0, columns[index].offsetLeft - grid.offsetLeft - ruler.offsetWidth);
    const recommended = plan && plan.rows[plan.best];
    const booked = recommended && slots[index].find(slot => slot.event.kind === "study" && slot.event.start === recommended.start);
    const first = booked || slots[index][0] || all[0];
    const hourHeight = columns[index].offsetHeight/(endHour-startHour);
    scroller.scrollTop = first ? Math.max(0,(first.top/60-startHour-1)*hourHeight) : 0;
}
el("prevWeek").onclick = () => { if (calendarState) showWeek(shiftDay(calendarFocus,-7)); };
el("nextWeek").onclick = () => { if (calendarState) showWeek(shiftDay(calendarFocus,7)); };
el("thisWeek").onclick = () => { if (calendarState) showWeek(calendarState.now.slice(0,10)); };

window.addEventListener("hashchange", navigate);
function handle(id, event, action) {
    el(id).addEventListener(event, async e => {
        e.preventDefault();
        const button = e.submitter || el(id);
        if (button.disabled) return;
        button.disabled = true;
        try { status(""); await action(); }
        catch (error) { status(error.message,true); }
        finally { button.disabled = false; }
    });
}
function inputs() {
    return {exam:exam.uid, totalDays:exam.totalDays, day:el("day").value, studyStart:el("studyStart").value,
        hard:[0,1,2,3].map(i => +el("h"+i).value), secure:[0,1,2,3].map(i => +el("m"+i).value),
        stress:+el("stress").value, cram:+el("cram").value, cost:+el("cost").value};
}
function sessionTime(row) {
    return clock(row.start) + "–" + clock(new Date(row.start).getTime() + row.minutes*60000);
}
function showDecision(result) {
    const winner = result.rows[result.best];
    el("choice").textContent = winner.name;
    el("reason").textContent = winner.minutes ? el("day").value + " · " + sessionTime(winner) + " Vancouver time · " + result.topic : el("day").value + " · All-day rest. Your time stays free.";
    el("rows").replaceChildren();
    for (const [i,row] of result.rows.entries()) {
        const tr = document.createElement("tr");
        if (i === result.best) tr.className = "winner";
        for (const value of [row.name, "10 × "+row.p_pass.toFixed(4)+" − "+row.trace.penalty+" × "+row.p_stress.toFixed(4),row.eu.toFixed(4), row.start ? sessionTime(row) : (row.fits ? "All day" : "No slot")]) {
            const td = document.createElement("td");
            td.textContent = value;
            tr.append(td);
        }
        el("rows").append(tr);
    }
    plan = result;
    sessionStorage.setItem("studyPlan",JSON.stringify(result));
}
el("examStart").addEventListener("input", () => { exam=null; clearPlan(); });
el("masteryForm").addEventListener("input", e => {
    if (e.target.id !== "preset" && !["day","studyStart"].includes(e.target.id)) el("preset").value="custom";
    clearPlan();
});
handle("examForm","submit",async () => {
    const start = el("examStart").value;
    let state = await api("state");
    const today = state.now.slice(0,10);
    const examDate = start.slice(0,10);
    // UTC midnights measure the difference between Vancouver calendar dates even across DST.
    const days = (Date.parse(examDate+"T00:00Z") - Date.parse(today+"T00:00Z")) / 86400000;
    if (days < 0) throw Error("Choose an upcoming exam.");
    const matches = state.events.filter(event => event.kind === "exam" && event.start.slice(0,16) === start);
    if (matches.length > 1) throw Error("Multiple calendar exams have this start time. Choose a unique exam time.");
    let item = matches[0];
    if (!item) {
        const saved = await api("exam",{examStart:start, title:"Course exam", totalDays:days});
        state = await api("state");
        item = state.events.find(event => event.uid === saved.uid);
        if (!item) throw Error("The saved exam could not be read from the calendar. Try again.");
    }
    const secondsLeft = Math.floor((Date.parse(item.start) - Date.parse(state.now)) / 1000);
    if (secondsLeft <= 0) throw Error("Choose an upcoming exam.");
    if (item.totalDays == null || item.totalDays < days) {
        await api("window",{exam:item.uid,totalDays:days});
        item.totalDays = days;
    }
    if (start !== el("examStart").value || page !== "exam") return;
    exam = item;
    el("day").min=today;
    el("day").max=start.slice(0,10);
    if (!el("day").value || el("day").value < today || el("day").value > el("day").max) el("day").value=today;
    const hours = Math.floor(secondsLeft / 3600);
    el("countdown").textContent = "Time until exam · "+Math.floor(hours/24)+"d "+hours%24+"h "+Math.floor(secondsLeft%3600/60)+"m";
    location.hash="mastery";
});
handle("masteryForm","submit",async () => {
    if (!exam) return;
    const version = revision;
    const result = await api("preview",inputs());
    if (version !== revision || page !== "mastery") return;
    showDecision(result);
    location.hash="decision";
});
handle("apply","click",async () => {
    const version = revision;
    const result = await api("apply",{...inputs(),previewedAction:plan.best});
    if (version !== revision) return;
    showDecision(result);
    status(result.message);
});
for (let n=1;n<=10;n++) el("cost").add(new Option(n + (n === 1 ? " point" : " points"), n));
el("cost").value = "8";
el("preset").addEventListener("change", () => {
    const cases = [
        [[0,0,0,0],[0,0,1,1],1,1], [[1,0,0,0],[0,0,1,1],1,1],
        [[1,1,0,0],[0,0,1,1],1,1], [[1,1,1,0],[0,0,1,1],1,1],
        [[1,1,1,1],[0,0,1,1],1,1], [[1,1,1,1],[0,0,0,0],4,5],
        [[0,0,0,0],[1,1,1,1],3,1]
    ];
    const c = cases[el("preset").value];
    if (!c) return;
    for (let i=0;i<c[0].length;i++) { el("h"+i).value=c[0][i]; el("m"+i).value=c[1][i]; }
    el("stress").value=c[2]; el("cram").value=c[3]; el("cost").value=8;
    clearPlan();
});
sessionStorage.removeItem("studyPlan");
navigate();

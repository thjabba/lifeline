#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include "platform/rio_service.hpp"
#include "app/json.hpp"
#include "app/rio_language.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <thread>

namespace lifeline {
namespace {
using Clock=std::chrono::steady_clock;
constexpr auto answer_limit=std::chrono::seconds(10);
struct Handle {
    HANDLE value=nullptr;
    Handle()=default;explicit Handle(HANDLE h):value(h){}
    Handle(Handle&& o)noexcept:value(o.value){o.value=nullptr;}
    Handle& operator=(Handle&& o)noexcept{if(this!=&o){reset();value=o.value;o.value=nullptr;}return *this;}
    ~Handle(){reset();}
    void reset(){if(value&&value!=INVALID_HANDLE_VALUE)CloseHandle(value);value=nullptr;}
    explicit operator bool()const{return value&&value!=INVALID_HANDLE_VALUE;}
};
std::filesystem::path environment_path(const char* name){const char* v=SDL_getenv(name);if(!v||!*v)return {};const std::string t(v);return std::filesystem::path(std::u8string(t.begin(),t.end()));}
sockaddr_in local(unsigned short port){sockaddr_in a{};a.sin_family=AF_INET;a.sin_port=htons(port);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);return a;}
unsigned short free_port(){
    const SOCKET s=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);if(s==INVALID_SOCKET)return 0;
    auto a=local(0);int size=sizeof a;unsigned short port=0;
    if(!bind(s,reinterpret_cast<sockaddr*>(&a),sizeof a)&&!getsockname(s,reinterpret_cast<sockaddr*>(&a),&size))port=ntohs(a.sin_port);
    closesocket(s);return port;
}
// Quotes one argument the way the C runtime reads it back.
std::wstring argument(const std::wstring& text){
    std::wstring r=L"\"";unsigned slashes=0;
    for(const wchar_t c:text){if(c==L'\\'){++slashes;r+=c;continue;}if(c==L'"'){r.append(slashes+1,L'\\');}slashes=0;r+=c;}
    r.append(slashes,L'\\');return r+L'"';
}
}
struct RioService::Impl {
    mutable std::mutex mutex;
    std::condition_variable_any changed;
    State state=State::off;std::string reason;
    bool wanted=false;unsigned short port=0;std::filesystem::path user;std::string language="it";
    std::string session,sent_session,scene,sent_scene;
    std::string origin; // Where the memory of this game starts: told once, or a new start of the service would undo the talk since then.
    std::deque<std::pair<std::string,std::string>> saves; // Game and message.
    struct Question {std::uint64_t id=0;std::string json;Clock::time_point asked;bool first=false;};
    std::optional<Question> question;std::optional<Reply> reply;
    std::uint64_t current=0;bool annul=false,answering=false;
    SOCKET open_question=INVALID_SOCKET;
    std::atomic_bool closing=false;
    Handle job,process;unsigned launches=0;
    std::jthread keeper,asker;

    Impl(){WSADATA data;if(WSAStartup(MAKEWORD(2,2),&data))throw std::runtime_error("Winsock");}
    ~Impl(){stop();WSACleanup();}
    // One HTTP/1.1 exchange. Another thread can shut the question's socket
    // down, which is how a newer sentence abandons an older one; only the
    // thread that opened it closes it, so its number is never reused meanwhile.
    std::string exchange(const std::string& method,const std::string& path,const std::string& body,int& status,int milliseconds,bool cancellable,std::uint64_t id=0){
        const SOCKET s=::socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);if(s==INVALID_SOCKET)throw std::runtime_error("socket");
        unsigned short target=0;
        {std::scoped_lock lock(mutex);target=port;if(cancellable){if(id!=current){closesocket(s);throw std::runtime_error("annullata");}open_question=s;}}
        struct Close {Impl& i;SOCKET s;bool c;~Close(){if(c){std::scoped_lock lock(i.mutex);if(i.open_question==s)i.open_question=INVALID_SOCKET;}closesocket(s);}}close{*this,s,cancellable};
        const auto abandoned=[&]{if(!cancellable)return false;std::scoped_lock lock(mutex);return id!=current;};
        const auto deadline=Clock::now()+std::chrono::milliseconds(milliseconds);
        const DWORD slice=DWORD(std::min(milliseconds,2000));setsockopt(s,SOL_SOCKET,SO_SNDTIMEO,reinterpret_cast<const char*>(&slice),sizeof slice);
        const DWORD wait=250;setsockopt(s,SOL_SOCKET,SO_RCVTIMEO,reinterpret_cast<const char*>(&wait),sizeof wait);
        const auto address=local(target);
        // Loopback answers at once; Windows would retry a closed port for two seconds.
        u_long nonblocking=1;ioctlsocket(s,FIONBIO,&nonblocking);
        if(connect(s,reinterpret_cast<const sockaddr*>(&address),sizeof address)&&WSAGetLastError()==WSAEWOULDBLOCK){
            fd_set done;FD_ZERO(&done);FD_SET(s,&done);const timeval limit{0,400000};int failure=0,size=sizeof failure;
            if(select(0,nullptr,&done,nullptr,&limit)!=1||getsockopt(s,SOL_SOCKET,SO_ERROR,reinterpret_cast<char*>(&failure),&size)||failure)throw std::runtime_error("servizio non raggiungibile");
        }
        nonblocking=0;ioctlsocket(s,FIONBIO,&nonblocking);
        if(abandoned())throw std::runtime_error("annullata");
        const auto request=method+" "+path+" HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json; charset=utf-8\r\nConnection: close\r\nContent-Length: "+std::to_string(body.size())+"\r\n\r\n"+body;
        for(std::size_t at=0;at<request.size();){const int n=send(s,request.data()+at,int(request.size()-at),0);if(n<=0)throw std::runtime_error("invio interrotto");at+=std::size_t(n);}
        std::string text;char buffer[8192];std::size_t head=std::string::npos,length=std::string::npos;
        for(;;){
            const int n=recv(s,buffer,sizeof buffer,0);
            if(n<0){if(WSAGetLastError()==WSAETIMEDOUT&&Clock::now()<deadline&&!closing&&!abandoned())continue;throw std::runtime_error(Clock::now()>=deadline?"tempo scaduto":"collegamento chiuso");}
            if(!n)break;
            text.append(buffer,std::size_t(n));if(text.size()>1u<<20)throw std::runtime_error("risposta troppo lunga");
            if(head==std::string::npos&&(head=text.find("\r\n\r\n"))!=std::string::npos){
                std::string lower=text.substr(0,head);for(auto& c:lower)if(c>='A'&&c<='Z')c=char(c+32);
                const auto at=lower.find("content-length:");if(at!=std::string::npos)length=std::size_t(std::strtoull(lower.c_str()+at+15,nullptr,10));
            }
            if(head!=std::string::npos&&length!=std::string::npos&&text.size()>=head+4+length)break;
        }
        if(head==std::string::npos||text.size()<12)throw std::runtime_error("risposta interrotta");
        status=std::atoi(text.c_str()+9);return text.substr(head+4);
    }
    void set(State value,std::string why={}){std::scoped_lock lock(mutex);if(state!=value)std::cout<<"Rio service: "<<(value==State::ready?"ready":value==State::starting?"starting":value==State::failed?"failed ":"off")<<why<<'\n';state=value;reason=std::move(why);changed.notify_all();}
    void launch(){
        // Tests can point at a service that is already running.
        if(const char* fixed=SDL_getenv("LIFELINE_RIO_PORTA");fixed&&*fixed){std::scoped_lock lock(mutex);port=static_cast<unsigned short>(std::atoi(fixed));return;}
        const char* base=SDL_GetBasePath();const std::string text(base?base:"");
        const auto here=std::filesystem::path(std::u8string(text.begin(),text.end()));
        auto script=environment_path("LIFELINE_RIO_SERVIZIO"),python=environment_path("LIFELINE_RIO_PYTHON");
        bool english=false;{std::scoped_lock lock(mutex);english=language=="en";}
        if(english)if(const auto own=environment_path("LIFELINE_RIO_SERVIZIO_EN");!own.empty())script=own; // Tests only.
        if(script.empty())script=english?rio_folder("cervello_en","servizio.py")/"servizio.py":rio_folder("cervello","servizio.py")/"servizio.py";
        if(english)std::cout<<"Rio service: English, "<<script.parent_path().filename().string()<<'/'<<script.filename().string()<<'\n';
        if(python.empty()){std::error_code none;python=here/"rio/python/python.exe";if(!std::filesystem::is_regular_file(python,none))python=(here/"../../strumenti/py/Scripts/python.exe").lexically_normal();}
        std::error_code error;
        if(!std::filesystem::is_regular_file(script,error))throw std::runtime_error("manca "+script.filename().string());
        if(!std::filesystem::is_regular_file(python,error))throw std::runtime_error("manca Python");
        const auto selected=free_port();if(!selected)throw std::runtime_error("nessuna porta libera");
        std::filesystem::path folder;{std::scoped_lock lock(mutex);port=selected;folder=user;}
        std::wstring command=argument(python.wstring())+L" "+argument(script.wstring())+L" --porta "+std::to_wstring(selected)+L" --padre "+std::to_wstring(GetCurrentProcessId());
        if(!folder.empty())command+=L" --utente "+argument(std::filesystem::absolute(folder).wstring());
        // Everything the service starts dies with the game, even after a crash:
        // Windows closes the job's last handle for us.
        Handle group(CreateJobObjectW(nullptr,nullptr));if(!group)throw std::runtime_error("job di Windows");
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        if(!SetInformationJobObject(group.value,JobObjectExtendedLimitInformation,&limits,sizeof limits))throw std::runtime_error("job di Windows");
        SECURITY_ATTRIBUTES inherit{sizeof inherit,nullptr,TRUE};
        Handle input(CreateFileW(L"NUL",GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,&inherit,OPEN_EXISTING,0,nullptr)),output(CreateFileW(L"NUL",GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,&inherit,OPEN_EXISTING,0,nullptr));
        STARTUPINFOEXW info{};info.StartupInfo.cb=sizeof info;info.StartupInfo.dwFlags=STARTF_USESTDHANDLES|STARTF_USESHOWWINDOW;info.StartupInfo.wShowWindow=SW_HIDE;
        info.StartupInfo.hStdInput=input.value;info.StartupInfo.hStdOutput=info.StartupInfo.hStdError=output.value;
        // Only these two handles are inherited: the game's own stay private.
        SIZE_T size=0;InitializeProcThreadAttributeList(nullptr,1,0,&size);std::vector<std::byte> storage(size);
        info.lpAttributeList=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(storage.data());HANDLE handles[]{input.value,output.value};
        if(!InitializeProcThreadAttributeList(info.lpAttributeList,1,0,&size))throw std::runtime_error("avvio");
        const bool listed=UpdateProcThreadAttribute(info.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,handles,sizeof handles,nullptr,nullptr);
        PROCESS_INFORMATION made{};std::vector<wchar_t> line(command.begin(),command.end());line.push_back(0);
        const bool ok=listed&&CreateProcessW(python.c_str(),line.data(),nullptr,nullptr,TRUE,CREATE_NO_WINDOW|CREATE_SUSPENDED|EXTENDED_STARTUPINFO_PRESENT,nullptr,script.parent_path().c_str(),&info.StartupInfo,&made);
        const auto failure=GetLastError();DeleteProcThreadAttributeList(info.lpAttributeList);
        if(!ok)throw std::runtime_error("avvio non riuscito ("+std::to_string(failure)+")");
        Handle thread(made.hThread),child(made.hProcess);
        if(!AssignProcessToJobObject(group.value,child.value)){TerminateProcess(child.value,1);throw std::runtime_error("job di Windows");}
        ResumeThread(thread.value);process=std::move(child);job=std::move(group);
    }
    void keep(std::stop_token stopping){
        const auto pause=[&](int ms){std::unique_lock lock(mutex);changed.wait_for(lock,stopping,std::chrono::milliseconds(ms),[&]{return annul||((session!=sent_session||scene!=sent_scene||!saves.empty())&&state==State::ready&&reachable);});};
        unsigned silent=0;Clock::time_point last_health{},ready_since{};
        while(!stopping.stop_requested()){
            try{
                if(!port_known()){++launches;set(State::starting);try{launch();}catch(...){std::scoped_lock lock(mutex);port=0;throw;}silent=0;}
                bool send_annul=false;std::string name,room,start;
                {std::scoped_lock lock(mutex);send_annul=annul;annul=false;if(session!=sent_session){name=session;start=origin;}if(scene!=sent_scene)room=scene;}
                int status=0;
                if(send_annul)try{exchange("POST","/annulla","{}",status,2000,false);}catch(const std::exception&){}
                if(reachable)tell_saves(false); // Before the game changes,
                if(!name.empty()&&reachable){exchange("POST","/inizio","{\"partita\":"+json::quote(name)+start+"}",status,3000,false);std::scoped_lock lock(mutex);sent_session=name;if(session==name)origin.clear();}
                if(reachable)tell_saves(true);  // or as soon as the service knows the new one.
                if(!room.empty()&&reachable){exchange("POST","/scena",room,status,3000,false);std::scoped_lock lock(mutex);sent_scene=room;}
                if(Clock::now()-last_health>=std::chrono::milliseconds(current_state()==State::starting?700:5000)){
                    last_health=Clock::now();
                    const auto health=json::Parser::parse(exchange("GET","/salute","",status,4000,false));silent=0;reachable=true;
                    if(health["pronto"].truth()){
                        // Ready only once it knows which game and which room: a sentence said
                        // in that instant would be answered by a Rio who remembers nothing.
                        bool told=false;{std::scoped_lock lock(mutex);told=(session.empty()||session==sent_session)&&(scene.empty()||scene==sent_scene);}
                        if(current_state()!=State::ready&&!told){last_health={};continue;}
                        if(current_state()!=State::ready)ready_since=Clock::now();set(State::ready);
                    }
                    else if(health["fase"].text()=="guasto")set(State::failed,health["motivo"].text().empty()?"il modello non parte":health["motivo"].text());
                    else set(State::starting,health["fase"].text());
                }
            }catch(const std::exception& e){
                reachable=false;
                const bool dead=process&&WaitForSingleObject(process.value,0)==WAIT_OBJECT_0;
                if(!process&&!port_known()){set(State::failed,e.what());break;} // Could not even start.
                if(dead||++silent>60){
                    // The program has gone: try again twice, then give up quietly.
                    job.reset();process.reset();{std::scoped_lock lock(mutex);port=0;sent_session.clear();sent_scene.clear();}silent=0;
                    // Three in a row, not three in a whole evening: having worked for a while, it starts from the beginning.
                    if(ready_since!=Clock::time_point{}&&last_health-ready_since>=std::chrono::seconds(60))launches=0;ready_since={};
                    if(launches>=3){set(State::failed,dead?"il programma si \xc3\xa8 chiuso":"il programma non risponde");break;}
                    set(State::starting);
                }else if(current_state()==State::ready&&silent>=2)set(State::starting);
            }
            pause(current_state()==State::ready?1000:400);
        }
    }
    bool reachable=false;
    void tell_saves(bool all){
        for(int status=0;;){
            std::string body;{std::scoped_lock lock(mutex);if(saves.empty()||(!all&&saves.front().first!=sent_session))return;body=saves.front().second;}
            exchange("POST","/salvato",body,status,3000,false);std::scoped_lock lock(mutex);if(!saves.empty())saves.pop_front();
        }
    }
    bool port_known()const{std::scoped_lock lock(mutex);return port!=0;}
    State current_state()const{std::scoped_lock lock(mutex);return state;}
    void answer(std::stop_token stopping){
        while(!stopping.stop_requested()){
            Question q;
            {std::unique_lock lock(mutex);if(!changed.wait(lock,stopping,[&]{return question.has_value();}))break;q=std::move(*question);question.reset();}
            Reply r;r.id=q.id;
            try{r.body=exchange("POST",q.first?"/iniziativa":"/frase",q.json,r.status,q.first?2000:int(std::chrono::duration_cast<std::chrono::milliseconds>(answer_limit).count()),true,q.id);}catch(const std::exception& e){r.error=e.what();}
            r.ms=unsigned(std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-q.asked).count());
            std::scoped_lock lock(mutex);if(r.id==current)reply=std::move(r);
        }
    }
    void drop_question(){ // The end of the connection also tells the service to stop.
        question.reset();reply.reset();if(open_question!=INVALID_SOCKET){shutdown(open_question,SD_BOTH);open_question=INVALID_SOCKET;}
    }
    void begin(){
        if(wanted)return;wanted=true;launches=0;state=State::starting;reason.clear();
        keeper=std::jthread([this](std::stop_token s){keep(s);});asker=std::jthread([this](std::stop_token s){answer(s);});
    }
    void stop(){
        if(!wanted)return;
        closing=true;{std::scoped_lock lock(mutex);current=0;drop_question();}
        keeper.request_stop();asker.request_stop();changed.notify_all();
        if(keeper.joinable())keeper.join();if(asker.joinable())asker.join();
        closing=false;
        if(process){
            // A short polite goodbye, so that the memory is written; then the
            // job closes whatever is still running.
            int status=0;try{exchange("POST","/fine","{}",status,1000,false);WaitForSingleObject(process.value,1500);}catch(const std::exception&){}
        }
        job.reset();process.reset();
        std::scoped_lock lock(mutex);wanted=false;port=0;state=State::off;reason.clear();sent_session.clear();scene.clear();sent_scene.clear();saves.clear();annul=false;reachable=false;
    }
};
RioService::RioService():impl_(std::make_unique<Impl>()){}
RioService::~RioService()=default;
RioService& RioService::instance(){static RioService service;return service;}
void RioService::start(const std::filesystem::path& user,const std::string& language){{std::scoped_lock lock(impl_->mutex);impl_->user=user;impl_->language=language;}impl_->begin();}
void RioService::stop(){impl_->stop();}
RioService::State RioService::state()const{std::scoped_lock lock(impl_->mutex);return impl_->state;}
std::string RioService::reason()const{std::scoped_lock lock(impl_->mutex);return impl_->reason;}
void RioService::session(const std::string& game,const std::string& from,const std::string& before){
    {std::scoped_lock lock(impl_->mutex);if(impl_->session==game)return;impl_->session=game;
     impl_->origin=(from.empty()?"":",\"da\":"+json::quote(from))+(before.empty()?"":",\"prima\":"+json::quote(before));}
    impl_->changed.notify_all();
}
void RioService::saved(const std::string& game,const std::string& mark){
    {std::scoped_lock lock(impl_->mutex);if(!impl_->wanted)return;impl_->saves.emplace_back(game,"{\"partita\":"+json::quote(game)+",\"segno\":"+json::quote(mark)+"}");if(impl_->saves.size()>40)impl_->saves.pop_front();}
    impl_->changed.notify_all();
}
void RioService::scene(const std::string& json){{std::scoped_lock lock(impl_->mutex);if(impl_->scene==json)return;impl_->scene=json;}impl_->changed.notify_all();}
void RioService::ask(std::uint64_t id,std::string json){
    {std::scoped_lock lock(impl_->mutex);impl_->drop_question();impl_->current=id;impl_->question=Impl::Question{id,std::move(json),Clock::now()};}
    impl_->changed.notify_all();
}
void RioService::ask_first(std::uint64_t id,std::string json){
    {std::scoped_lock lock(impl_->mutex);impl_->drop_question();impl_->current=id;impl_->question=Impl::Question{id,std::move(json),Clock::now(),true};}
    impl_->changed.notify_all();
}
std::optional<RioService::Reply> RioService::take(){std::scoped_lock lock(impl_->mutex);auto r=std::move(impl_->reply);impl_->reply.reset();return r;}
void RioService::cancel(){
    {std::scoped_lock lock(impl_->mutex);const bool pending=impl_->current!=0;impl_->current=0;impl_->drop_question();if(!pending)return;impl_->annul=true;}
    impl_->changed.notify_all();
}
}

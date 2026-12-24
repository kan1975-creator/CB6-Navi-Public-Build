from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path,a,b):
    p=root/path
    s=p.read_text()
    assert s.count(a)==1,(path,a,s.count(a))
    p.write_text(s.replace(a,b,1))
base="libs/drape_frontend/"
p=base+"message_subclasses.hpp"
edit(p,"class UpdateUserMarksMessage : public Message\n{\npublic:","class UpdateUserMarksMessage : public Message\n{\npublic:\n  uint64_t m_cb6Generation = 0;\n  int64_t m_cb6SubmittedNs = 0;")
edit(p,"using FlushUserMarksMessage = FlushRenderDataMessage<TUserMarksRenderData, Message::Type::FlushUserMarks>;","class FlushUserMarksMessage : public FlushRenderDataMessage<TUserMarksRenderData, Message::Type::FlushUserMarks>\n{\npublic:\n  using FlushRenderDataMessage<TUserMarksRenderData, Message::Type::FlushUserMarks>::FlushRenderDataMessage;\n  uint64_t m_cb6Generation = 0;\n  int64_t m_cb6SubmittedNs = 0;\n};")
p=base+"drape_engine.cpp"
edit(p,"void DrapeEngine::UpdateUserMarks(UserMarksProvider * provider, bool firstTime)","void DrapeEngine::UpdateUserMarks(UserMarksProvider * provider, bool firstTime)")
edit(p,"        make_unique_dp<UpdateUserMarksMessage>(std::move(justCreatedIdCollection), std::move(removedIdCollection),\n                                               std::move(marksRenderCollection), std::move(linesRenderCollection)),","        [&]() {\n          static std::atomic<uint64_t> sequence{0};\n          auto msg = make_unique_dp<UpdateUserMarksMessage>(std::move(justCreatedIdCollection), std::move(removedIdCollection),\n                                               std::move(marksRenderCollection), std::move(linesRenderCollection));\n          msg->m_cb6Generation = ++sequence;\n          msg->m_cb6SubmittedNs = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();\n          return msg;\n        }(),")
p=root/p
p.write_text("#include <atomic>\n#include <chrono>\n"+p.read_text())
edit(base+"backend_renderer.hpp","  drape_ptr<UserMarkGenerator> m_userMarkGenerator;","  uint64_t m_cb6Generation = 0;\n  int64_t m_cb6SubmittedNs = 0;\n  drape_ptr<UserMarkGenerator> m_userMarkGenerator;")
p=base+"backend_renderer.cpp"
edit(p,"    ref_ptr<UpdateUserMarksMessage> msg = message;","    ref_ptr<UpdateUserMarksMessage> msg = message;\n    m_cb6Generation = msg->m_cb6Generation;\n    m_cb6SubmittedNs = msg->m_cb6SubmittedNs;")
edit(p,"  m_commutator->PostMessage(ThreadsCommutator::RenderThread,\n                            make_unique_dp<FlushUserMarksMessage>(std::move(renderData)), MessagePriority::Normal);","  auto msg = make_unique_dp<FlushUserMarksMessage>(std::move(renderData));\n  msg->m_cb6Generation = m_cb6Generation;\n  msg->m_cb6SubmittedNs = m_cb6SubmittedNs;\n  m_commutator->PostMessage(ThreadsCommutator::RenderThread, std::move(msg), MessagePriority::Normal);")
edit(base+"frontend_renderer.cpp","    ref_ptr<FlushUserMarksMessage> msg = message;","    ref_ptr<FlushUserMarksMessage> msg = message;\n    LOG(LINFO, (\"CB6Perf mark_batch_received\", msg->m_cb6Generation, msg->m_cb6SubmittedNs));")
# This is batch receipt instrumentation only; never infer facility completion from it.

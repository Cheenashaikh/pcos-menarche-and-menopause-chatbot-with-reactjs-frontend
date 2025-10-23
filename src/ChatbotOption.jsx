import React, { useState, useEffect } from "react";
import { FaRobot } from "react-icons/fa";
import { IoIosSend } from "react-icons/io";
import "./ChatbotOption.css";

const API_URL = "http://127.0.0.1:8000";

const ChatbotOption = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    { from: "bot", text: "Hey there 👋 How can I help you today?" },
  ]);
  const [input, setInput] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [threadId, setThreadId] = useState(null);

  
  useEffect(() => {
    if (isOpen) {
      fetch(`${API_URL}/threads`)
        .then((res) => res.json())
        .then((data) => {
          setChatHistory(
            data.threads.map((id, index) => ({
              id,
              title: `Chat ${index + 1}`,
              messages: [],
            }))
          );
        })
        .catch((err) => console.error("Error fetching threads:", err));
    }
  }, [isOpen]);


  const handleNewChat = async () => {
    try {
      const res = await fetch(`${API_URL}/new_thread`, { method: "POST" });
      const data = await res.json();
      setThreadId(data.thread_id);
      setMessages([{ from: "bot", text: "New chat started. How can I assist?" }]);
    } catch (err) {
      console.error("Error creating new chat:", err);
    }
  };


  const handleHistoryClick = async (chat) => {
    try {
      const res = await fetch(`${API_URL}/conversation/${chat.id}`);
      const data = await res.json();
      setThreadId(chat.id);
      setMessages(
        data.messages.map((m) => ({
          from: m.role === "assistant" ? "bot" : "user",
          text: m.content,
        }))
      );
    } catch (err) {
      console.error("Error loading chat:", err);
    }
  };


  const handleSend = async () => {
    if (input.trim() === "") return;

    const userMsg = { from: "user", text: input };
    setMessages((prev) => [...prev, userMsg]);
    const tempInput = input;
    setInput("");

    try {
      
      let currentThreadId = threadId;
      if (!currentThreadId) {
        const res = await fetch(`${API_URL}/new_thread`, { method: "POST" });
        const data = await res.json();
        currentThreadId = data.thread_id;
        setThreadId(currentThreadId);
      }

      
      const eventSource = new EventSource(
        `${API_URL}/chat_stream?thread_id=${currentThreadId}&message=${encodeURIComponent(
          tempInput
        )}`
      );

      
      const botMsg = { from: "bot", text: "" };
      setMessages((prev) => [...prev, botMsg]);

      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        botMsg.text += data.chunk;
        setMessages((prev) => {
          const newMsgs = [...prev];
          newMsgs[newMsgs.length - 1] = botMsg;
          return newMsgs;
        });
      };

      eventSource.onerror = () => {
        eventSource.close();
      };
    } catch (err) {
      console.error("Error sending message:", err);
      setMessages((prev) => [
        ...prev,
        { from: "bot", text: "⚠️ Error connecting to the server." },
      ]);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter") handleSend();
  };

  const toggleChat = () => setIsOpen(!isOpen);

  return (
    <div className="chatbot-container">
      
      <button className="chatbot-button" onClick={toggleChat}>
        <FaRobot />
      </button>

      {isOpen && (
        <div className="chatbot-fullscreen">
          
          <div className="chatbot-sidebar">
            <h2>ChatGPT Clone 🤖</h2>
            <button className="new-chat-btn" onClick={handleNewChat}>
              + New Chat
            </button>
            <div className="chat-history">
              {chatHistory.length === 0 ? (
                <p className="no-history">No previous chats</p>
              ) : (
                chatHistory.map((chat) => (
                  <div
                    key={chat.id}
                    className="chat-item"
                    onClick={() => handleHistoryClick(chat)}
                  >
                    {chat.title}
                  </div>
                ))
              )}
            </div>
            <button className="close-btn" onClick={toggleChat}>
              Close
            </button>
          </div>

          <div className="chatbot-main">
            <div className="chatbot-header">
              <span>Chatbot</span>
            </div>

            <div className="chatbot-messages">
              {messages.map((msg, index) => (
                <div
                  key={index}
                  className={`chat-message ${msg.from === "bot" ? "bot" : "user"}`}
                >
                  {msg.text}
                </div>
              ))}
            </div>

            <div className="chatbot-input">
              <input
                type="text"
                placeholder="Type a message..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
              />
              <button onClick={handleSend}>
                <IoIosSend />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatbotOption;

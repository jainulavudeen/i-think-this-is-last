document.addEventListener('DOMContentLoaded', function() {
  // Add click gesture for quiz radio buttons
  const radios = document.querySelectorAll('input[type="radio"]');
  radios.forEach(radio => {
    radio.addEventListener('change', function() {
      // Remove 'selected' class from all options in the same question
      const questionDiv = this.closest('div');
      const labels = questionDiv.querySelectorAll('label');
      labels.forEach(label => label.classList.remove('selected'));
      // Add 'selected' class to the clicked label
      this.parentElement.classList.add('selected');
    });
  });

  // Optional: Add scroll animation for cards
  const cards = document.querySelectorAll('.card');
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.animationPlayState = 'running';
      }
    });
  });
  cards.forEach(card => {
    card.style.animationPlayState = 'paused';
    observer.observe(card);
  });

  // Typing animation for welcome text
  const welcomeText = document.getElementById('welcome-text');
  if (welcomeText) {
    const text = welcomeText.textContent;
    welcomeText.textContent = '';
    let i = 0;
    const typeWriter = function() {
      if (i < text.length) {
        welcomeText.textContent += text.charAt(i);
        i++;
        setTimeout(typeWriter, 50);
      }
    };
    setTimeout(typeWriter, 500); // Delay start
  }

  // Animate progress bars on load
  const progressFills = document.querySelectorAll('.progress-fill');
  progressFills.forEach(fill => {
    const randomProgress = Math.floor(Math.random() * 100) + 1; // Random progress for demo
    fill.style.setProperty('--progress-width', randomProgress + '%');
    fill.style.width = randomProgress + '%';
    // Update progress text
    const card = fill.closest('.section-card');
    const progressText = card.querySelector('.progress-text');
    if (progressText) {
      progressText.textContent = randomProgress + '% Complete';
    }
  });

  // Add hover sound effect or vibration (if supported)
  const sectionCards = document.querySelectorAll('.section-card');
  sectionCards.forEach(card => {
    card.addEventListener('mouseenter', function() {
      // Optional: Add subtle vibration
      if (navigator.vibrate) {
        navigator.vibrate(50);
      }
    });
  });

  // Smooth scroll for section links
  const sectionLinks = document.querySelectorAll('.section-link');
  sectionLinks.forEach(link => {
    link.addEventListener('click', function(e) {
      // Optional: Add loading animation
      e.target.style.transform = 'scale(0.95)';
      setTimeout(function() {
        e.target.style.transform = 'scale(1)';
      }, 150);
    });
  });

  // Animate stat cards on scroll
  const statCards = document.querySelectorAll('.stat-card');
  const statObserver = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.animation = 'bounceIn 0.8s ease-out';
      }
    });
  });
  statCards.forEach(card => {
    statObserver.observe(card);
  });

  // Add bounceIn animation
  const style = document.createElement('style');
  style.textContent = '@keyframes bounceIn { 0% { transform: scale(0.3); opacity: 0; } 50% { transform: scale(1.05); } 70% { transform: scale(0.9); } 100% { transform: scale(1); opacity: 1; } }';
  document.head.appendChild(style);

  // Peer Q&A Enhancements
  // Character count and auto-resize for ask form
  const questionTextarea = document.getElementById('question');
  const charCount = document.getElementById('charCount');
  if (questionTextarea && charCount) {
    questionTextarea.addEventListener('input', function() {
      const length = this.value.length;
      charCount.textContent = length;
      if (length > 450) {
        charCount.style.color = '#e53e3e';
      } else {
        charCount.style.color = '#a0aec0';
      }
      // Auto-resize
      this.style.height = 'auto';
      this.style.height = this.scrollHeight + 'px';
    });
  }

  // Modal handling for success
  const successModal = document.getElementById('successModal');
  const closeModal = document.getElementById('closeModal');
  if (closeModal) {
    closeModal.addEventListener('click', function() {
      successModal.style.display = 'none';
      window.location.href = '{{ url_for("routes.peer_questions") }}';
    });
  }

  // Show modal on form submit success (server-side will need to handle, but for now assume)
  const askForm = document.getElementById('askForm');
  if (askForm) {
    askForm.addEventListener('submit', function(e) {
      const postBtn = document.getElementById('postBtn');
      if (postBtn) {
        postBtn.textContent = 'Posting...';
        postBtn.disabled = true;
      }
      // On success, show modal (in real, server redirects or JS handles)
    });
  }

  // Hover effects for question cards
  const questionCards = document.querySelectorAll('.question-card');
  questionCards.forEach(card => {
    card.addEventListener('mouseenter', function() {
      this.style.transform = 'translateY(-5px) scale(1.01)';
    });
    card.addEventListener('mouseleave', function() {
      this.style.transform = 'translateY(0) scale(1)';
    });
  });

  // Auto-scroll for chat messages (already in inline script, but reinforce)
  const chatMessages = document.getElementById('chat-messages');
  if (chatMessages) {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }
});
